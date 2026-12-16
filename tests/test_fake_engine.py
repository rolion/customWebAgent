import pytest

from src.webagent.fake_engine import ask


def test_pregunta_normal_devuelve_respuesta_con_fuentes_sin_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    resultado = ask("¿Qué dice el documento?")

    assert resultado["respuesta"].strip()
    assert resultado["fuentes"]
    assert all(isinstance(fuente, str) and fuente for fuente in resultado["fuentes"])


def test_disparador_sinfuentes_devuelve_respuesta_sin_fuentes():
    resultado = ask("/sinfuentes")

    assert resultado["respuesta"].strip()
    assert resultado["fuentes"] == []


def test_disparador_error_lanza_una_excepcion():
    with pytest.raises(RuntimeError):
        ask("/error")


@pytest.mark.parametrize("pregunta", ["qué es /error", "/ERROR", "usa /sinfuentes"])
def test_los_disparadores_deben_ser_la_pregunta_completa_y_exacta(pregunta):
    assert ask(pregunta)["fuentes"]
