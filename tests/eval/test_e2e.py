"""De punta a punta: preguntar en la UI y evaluar lo que se ve."""

import pytest
from llama_index.core.schema import MetadataMode

from app import _crear_motor
from src.webagent.engine import in_reading_order
from tests.eval.browser import ask_in_ui, serve
from tests.eval.checks import (
    METRIC_THRESHOLD,
    check_document_over_world,
    check_refusal,
    citation_hit,
)
from tests.eval.run import E2E_IDS, Answer

pytestmark = pytest.mark.eval


@pytest.fixture(scope="module")
def ui(book_index, llm):
    from tests.eval.costs import MeteredLLM

    meter = MeteredLLM(llm)
    with serve(_crear_motor(book_index[0], meter)) as url:
        yield url, meter


@pytest.mark.parametrize("question_id", E2E_IDS)
def test_pregunta_en_la_ui(ui, book_index, page, golden_set, report, question_id):
    from llama_index.core.utils import get_tokenizer

    from src.webagent.config import load_query_config
    from tests.eval.metrics import measure

    url, meter = ui
    question = next(q for q in golden_set if q.id == question_id)
    meter.take(embedding_tokens=0)  # lo que dejó a medias una pregunta que falló
    page.goto(url)
    respuesta, fuentes = ask_in_ui(page, question.input)
    usage = meter.take(embedding_tokens=len(get_tokenizer()(question.input)))
    report.add_answer(Answer(question, respuesta, fuentes, [], usage), section="e2e")

    if question_id == "q10":
        check_refusal(respuesta, fuentes)
        return
    if question_id == "q08":
        check_document_over_world(question_id, respuesta)
    assert citation_hit(question.source, fuentes), f"Cita inesperada: {fuentes}"

    retriever = book_index[0].as_retriever(similarity_top_k=load_query_config().top_k)
    nodes = in_reading_order(retriever.retrieve(question.input))
    context = [node.node.get_content(MetadataMode.NONE) for node in nodes]
    results = measure(question.input, respuesta, question.expected_output, context)
    for metric, (score, cost, reason) in results.items():
        report.add_metric(question_id, metric, score, section="e2e", reason=reason)
        report.add_judge_cost(cost)
    low = {m: s for m, (s, *_) in results.items() if s is None or s < METRIC_THRESHOLD}
    assert not low, f"Bajo el umbral: {low}"
