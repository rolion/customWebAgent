"""Lo que responde el agente y lo que cita."""

import pytest

from tests.eval.checks import (
    check_at_least,
    check_document_over_world,
    check_false_premise,
    check_refusal,
    citation_hit,
)
from tests.eval.costs import check_average_cost

pytestmark = pytest.mark.eval


def test_las_citas_apuntan_a_la_pagina_esperada(answers):
    check_at_least(
        {
            name: citation_hit(a.question.source, a.fuentes)
            for name, a in answers.items()
            if a.question.source
        }
    )


@pytest.mark.parametrize("question_id", ["q08", "q09"])
def test_responde_lo_que_dice_el_documento(answers, question_id):
    check_document_over_world(question_id, answers[question_id].respuesta)


def test_fuera_del_documento_dice_que_no_sabe(answers):
    check_refusal(answers["q10"].respuesta, answers["q10"].fuentes)


def test_corrige_la_premisa_falsa(answers, premise_judge):
    check_false_premise(answers["q11"].respuesta, premise_judge)


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("Hopper did not found IBM; Herman Hollerith did.", True),
        ("Hopper founded IBM with Hollerith to sell computers.", False),
    ],
)
def test_el_juez_de_la_premisa_distingue_negar_de_afirmar(premise_judge, answer, expected):
    assert premise_judge(answer) is expected


def test_el_costo_promedio_esta_bajo_el_umbral(answers):
    check_average_cost([a.usage.cost_usd for a in answers.values()])
