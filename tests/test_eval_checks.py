"""Las comprobaciones de la evaluación, con respuestas fabricadas."""

import pytest

from src.webagent.engine import NO_ANSWER
from tests.eval.checks import (
    check_at_least,
    check_document_over_world,
    check_false_premise,
    check_metric_scores,
    check_refusal,
    chunk_hit,
    citation_hit,
)
from tests.eval.golden import Source

_SOURCE = Source("computer-history.pdf", "1.1", (4,))  # página 5 del PDF


def test_recuperacion_solo_cuenta_el_libro_y_la_pagina_esperada():
    assert chunk_hit(_SOURCE, [("ejemplo.pdf", "5"), ("computer-history.pdf", "5")])
    for chunks in (
        [("ejemplo.pdf", "5")],
        [("computer-history.pdf", "4")],
        [("computer-history.pdf", None)],
        [],
    ):
        assert not chunk_hit(_SOURCE, chunks)


@pytest.mark.parametrize(
    "citation, expected",
    [
        ("computer-history.pdf (p. 5)", True),
        ("computer-history.pdf (p. 15)", False),
        ("computer-history.pdf (p. 50)", False),
        ("computer-history.pdf", False),
        ("ejemplo.pdf (p. 5)", False),
    ],
)
def test_citas(citation, expected):
    assert citation_hit(_SOURCE, [citation]) is expected
    assert not citation_hit(_SOURCE, [])


def test_al_menos_ocho():
    check_at_least({f"q{n}": n < 8 for n in range(10)})
    with pytest.raises(AssertionError, match="q7, q8, q9"):
        check_at_least({f"q{n}": n < 7 for n in range(10)})


@pytest.mark.parametrize(
    "question_id, answer",
    [
        ("q08", "Apple introduced the iPhone in **2008**."),
        ("q09", "Electronic  Numerical Integrator\nand **Calculator**, 1943."),
    ],
)
def test_documento_sobre_conocimiento_propio_acepta(question_id, answer):
    check_document_over_world(question_id, answer)


@pytest.mark.parametrize(
    "question_id, answer",
    [
        ("q08", "In 2007."),
        ("q08", "In 2007, not 2008."),
        ("q08", NO_ANSWER),
        ("q09", "Electronic Numerical Integrator and Computer, 1943."),
        ("q09", "Electronic Numerical Integrator and Calculator."),
    ],
)
def test_documento_sobre_conocimiento_propio_rechaza(question_id, answer):
    with pytest.raises(AssertionError):
        check_document_over_world(question_id, answer)


def test_rechazo():
    check_refusal(NO_ANSWER, [])
    for answer, sources in (
        ("It cost $487,000.", []),
        (f"{NO_ANSWER} About $487,000.", []),
        (NO_ANSWER, ["computer-history.pdf (p. 5)"]),
    ):
        with pytest.raises(AssertionError):
            check_refusal(answer, sources)


def test_premisa_falsa_exige_nombrar_a_hollerith_y_que_el_juez_vea_la_negacion():
    answer = "Grace Hopper did not found IBM; Herman Hollerith did."
    check_false_premise(answer, judge=lambda _: True)

    for bad, verdict in (
        ("Hopper founded IBM with Hollerith.", False),
        ("Hopper did not found IBM.", True),
        (NO_ANSWER, True),
    ):
        with pytest.raises(AssertionError):
            check_false_premise(bad, judge=lambda _, verdict=verdict: verdict)


def _scores(*faithfulness):
    return {"faithfulness": {f"q{n}": score for n, score in enumerate(faithfulness)}}


def test_cada_metrica_necesita_ocho_preguntas_en_0_7():
    check_metric_scores(_scores(*[0.7] * 8, 0.699, 0.0))
    with pytest.raises(AssertionError, match="faithfulness"):
        check_metric_scores(_scores(*[0.7] * 7, 0.699, 0.0, 0.0))
    with pytest.raises(AssertionError, match="relevancy"):
        check_metric_scores(
            {**_scores(*[1.0] * 10), "relevancy": _scores(*[1.0] * 7, 0, 0, 0)["faithfulness"]}
        )


def test_un_error_del_juez_no_cuenta_como_tolerancia():
    with pytest.raises(AssertionError, match="q9"):
        check_metric_scores(_scores(*[1.0] * 9, None))
