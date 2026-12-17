"""El golden set de la evaluación: completo, válido y sin sumar dos veces la página."""

import copy
import json

import pytest

from tests.eval.golden import (
    GOLDEN_SET_PATH,
    GoldenSetError,
    load_golden_set,
    parse_golden_set,
)

_RAW = json.loads(GOLDEN_SET_PATH.read_text(encoding="utf-8"))


def _altered(change) -> list[dict]:
    raw = copy.deepcopy(_RAW)
    change(raw)
    return raw


def test_el_set_del_repositorio_tiene_las_once_preguntas_completas():
    questions = load_golden_set()

    assert [question.id for question in questions] == [f"q{n:02}" for n in range(1, 12)]
    assert [question.id for question in questions if question.source is None] == ["q10"]
    assert all(q.source.file == "computer-history.pdf" for q in questions if q.source)


def test_la_pagina_del_pdf_es_la_impresa_mas_uno_y_no_modifica_el_set():
    questions = {question.id: question for question in load_golden_set()}

    assert questions["q01"].source.pdf_pages == (4,)
    assert questions["q03"].source.pdf_pages == (5, 6)
    assert questions["q05"].source.pdf_pages == (5, 12, 13)
    assert questions["q05"].source.pdf_pages == (5, 12, 13)
    assert questions["q05"].source.pages == (4, 11, 12)


@pytest.mark.parametrize("field", ["id", "type", "input", "expected_output"])
def test_falta_un_campo_de_la_pregunta(field):
    raw = _altered(lambda items: items[0].pop(field))

    with pytest.raises(GoldenSetError, match=field):
        parse_golden_set(raw)


@pytest.mark.parametrize("field", ["file", "section", "pages"])
def test_falta_un_campo_de_la_fuente(field):
    raw = _altered(lambda items: items[0]["source"].pop(field))

    with pytest.raises(GoldenSetError, match=f"q01.*{field}"):
        parse_golden_set(raw)


@pytest.mark.parametrize("pages", [[], [0], [-1], ["3"], [56], [True]])
def test_paginas_invalidas(pages):
    raw = _altered(lambda items: items[0]["source"].update(pages=pages))

    with pytest.raises(GoldenSetError, match="q01.*pages"):
        parse_golden_set(raw)


def test_id_repetido():
    raw = _altered(lambda items: items[1].update(id="q01"))

    with pytest.raises(GoldenSetError, match="repetido.*q01"):
        parse_golden_set(raw)


def test_menos_de_diez_preguntas():
    with pytest.raises(GoldenSetError, match="10"):
        parse_golden_set(_RAW[:9])


def test_sin_fuente_solo_se_admite_fuera_de_alcance():
    raw = _altered(lambda items: items[0].update(source=None))

    with pytest.raises(GoldenSetError, match="q01.*source"):
        parse_golden_set(raw)


@pytest.mark.parametrize("content", ["", "[", "[]", "{}"])
def test_archivo_vacio_o_mal_formado(tmp_path, content):
    path = tmp_path / "golden.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(GoldenSetError):
        load_golden_set(path)
