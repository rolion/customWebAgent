"""La captura de la UI, con un motor falso: no gasta crédito."""

import time

import pytest

from tests.eval.browser import ask_in_ui, serve

pytestmark = pytest.mark.eval


def _motor(pregunta, turnos, idioma=None):
    if pregunta == "falla":
        raise RuntimeError("sin motor")
    if pregunta == "lenta":
        time.sleep(2)
        return {"respuesta": "**Tarde**", "fuentes": ["libro.pdf (p. 5)"]}
    return {"respuesta": "No lo sé.", "fuentes": []}


@pytest.fixture(scope="module")
def url():
    with serve(_motor) as address:
        yield address


def test_captura_cada_turno_sin_mezclarlos(url, page):
    page.goto(url)

    assert ask_in_ui(page, "lenta") == ("Tarde", ["libro.pdf (p. 5)"])
    assert ask_in_ui(page, "otra") == ("No lo sé.", [])


def test_un_error_de_la_ui_no_se_toma_como_respuesta(url, page):
    page.goto(url)

    with pytest.raises(AssertionError, match="error"):
        ask_in_ui(page, "falla")
