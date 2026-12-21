"""La corrida de la evaluación, con LLM y embeddings falsos."""

import json
from types import SimpleNamespace

import pytest
from llama_index.core import MockEmbedding

from tests.eval.costs import MeteredLLM, Usage
from tests.eval.golden import load_golden_set
from tests.eval.run import (
    Answer,
    answer_question,
    BOOK_PATH,
    E2E_IDS,
    METRIC_NAMES,
    PrerequisiteError,
    Report,
    build_book_index,
    check_prerequisites,
    run_golden_set,
)


class _LLM:
    def __init__(self, fail_after=None):
        self.calls = 0
        self._fail_after = fail_after

    def chat(self, messages):
        if self.calls == self._fail_after:
            raise RuntimeError(r"401 sk-secreta en C:\ruta\local")
        self.calls += 1
        return SimpleNamespace(
            raw=SimpleNamespace(usage=SimpleNamespace(prompt_tokens=100, completion_tokens=10)),
            message=SimpleNamespace(content="Respuesta."),
        )


@pytest.fixture(scope="module")
def book(tmp_path_factory):
    return build_book_index(tmp_path_factory.mktemp("eval"), embed_model=MockEmbedding(embed_dim=1536))


def _run(book, tmp_path, llm):
    index, data_dir = book
    path = tmp_path / "report.json"
    questions = load_golden_set()[:2]
    run_golden_set(questions, index, llm, Report(path), data_dir, top_k=3)
    return json.loads(path.read_text(encoding="utf-8"))


def test_el_indice_temporal_solo_tiene_el_libro(book):
    assert [path.name for path in book[1].iterdir()] == [BOOK_PATH.name]


def test_el_informe_tiene_respuesta_fuentes_tokens_y_promedio(book, tmp_path):
    report = _run(book, tmp_path, _LLM())

    assert report["complete"] is False  # faltan las pruebas que leen la corrida
    entry = report["questions"]["q01"]
    assert entry["answer"] == "Respuesta."
    assert entry["sources"][0].startswith("computer-history.pdf (p. ")
    assert (entry["input_tokens"], entry["output_tokens"]) == (100, 10)
    assert entry["embedding_tokens"] > 0
    assert report["average_cost_usd"] == pytest.approx(
        sum(q["cost_usd"] for q in report["questions"].values()) / 2
    )


def test_un_error_a_mitad_deja_informe_parcial_sin_secretos(book, tmp_path):
    with pytest.raises(RuntimeError):
        _run(book, tmp_path, _LLM(fail_after=1))

    text = (tmp_path / "report.json").read_text(encoding="utf-8")
    report = json.loads(text)
    assert report["complete"] is False
    assert report["error"] == "RuntimeError"
    assert list(report["questions"]) == ["q01"]
    assert "sk-" not in text and "ruta" not in text


@pytest.mark.parametrize(
    "missing, score, complete",
    [(None, 0.9, True), (None, None, False), ("metric", 0.9, False), ("e2e", 0.9, False)],
)
def test_el_informe_solo_esta_completo_si_se_midio_todo(
    book, tmp_path, missing, score, complete
):
    index, data_dir = book
    path = tmp_path / "report.json"
    report = Report(path)
    questions = load_golden_set()
    answers = run_golden_set(questions, index, _LLM(), report, data_dir, top_k=3)
    e2e = E2E_IDS[:-1] if missing == "e2e" else E2E_IDS
    for name in e2e:
        report.add_answer(answers[name], section="e2e")
    for section, names in (("questions", answers), ("e2e", e2e)):
        for name in names:
            for metric in METRIC_NAMES if answers[name].question.source else ():
                if not (missing == "metric" and name == "q11"):
                    report.add_metric(name, metric, score, section=section)

    report.finish(questions)

    assert json.loads(path.read_text(encoding="utf-8"))["complete"] is complete
    assert any(line.startswith("q01: 100 entrada") for line in report.summary())


@pytest.mark.parametrize(
    "api_key, book_path, find, expected",
    [
        ("", BOOK_PATH, lambda name: True, "OPENAI_API_KEY"),
        ("sk-x", BOOK_PATH.with_name("no-esta.pdf"), lambda name: True, "no-esta.pdf"),
        ("sk-x", BOOK_PATH, lambda name: None, "requirements-eval.txt"),
    ],
)
def test_sin_requisitos_dice_que_falta(api_key, book_path, find, expected):
    with pytest.raises(PrerequisiteError, match=expected):
        check_prerequisites(api_key, book_path, find)


def test_el_informe_guarda_la_explicacion_del_juez(tmp_path):
    path = tmp_path / "informe.json"
    report = Report(path)
    question = load_golden_set()[0]
    report.add_answer(Answer(question, "r", [], [], Usage(1, 1, 1)))

    report.add_metric(question.id, "faithfulness", 0.5, reason="inventa un dato")

    entry = json.loads(path.read_text(encoding="utf-8"))["questions"][question.id]
    assert entry["metrics"] == {"faithfulness": 0.5}
    assert entry["reasons"] == {"faithfulness": "inventa un dato"}


def test_el_juez_recibe_los_fragmentos_en_orden_de_lectura(book):
    index, data_dir = book
    nodes = sorted(
        index.as_retriever(similarity_top_k=8).retrieve("x"),
        key=lambda node: int(node.node.metadata["page_label"]),
        reverse=True,
    )
    retriever = SimpleNamespace(retrieve=lambda query: nodes)
    reversed_index = SimpleNamespace(as_retriever=lambda **options: retriever)

    answer = answer_question(
        load_golden_set()[0], reversed_index, MeteredLLM(_LLM()), data_dir, top_k=8
    )

    pages = [int(chunk.page) for chunk in answer.chunks]
    assert pages == sorted(pages) and len(pages) == 8
