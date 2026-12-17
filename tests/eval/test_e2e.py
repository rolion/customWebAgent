"""De punta a punta: preguntar en la UI y evaluar lo que se ve."""

import pytest
from llama_index.core.schema import MetadataMode

from app import _crear_motor
from tests.eval.browser import ask_in_ui, serve
from tests.eval.checks import (
    METRIC_THRESHOLD,
    check_document_over_world,
    check_refusal,
    citation_hit,
)

pytestmark = pytest.mark.eval


@pytest.fixture(scope="module")
def ui(book_index, llm):
    from tests.eval.costs import MeteredLLM

    meter = MeteredLLM(llm)
    with serve(_crear_motor(book_index[0], meter)) as url:
        yield url, meter


@pytest.mark.parametrize("question_id", ["q02", "q08", "q10"])
def test_pregunta_en_la_ui(ui, book_index, page, golden_set, report, question_id):
    from llama_index.core.utils import get_tokenizer

    from src.webagent.config import load_query_config
    from tests.eval.metrics import measure
    from tests.eval.run import Answer

    url, meter = ui
    question = next(q for q in golden_set if q.id == question_id)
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
    context = [
        node.node.get_content(MetadataMode.NONE) for node in retriever.retrieve(question.input)
    ]
    for metric, (score, cost) in measure(
        question.input, respuesta, question.expected_output, context
    ).items():
        report.add_metric(question_id, metric, score, section="e2e")
        report.add_judge_cost(cost)
        assert score is not None and score >= METRIC_THRESHOLD, f"{metric}: {score}"
