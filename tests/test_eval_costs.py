"""Tokens, costo estimado y umbral, sin llamar a OpenAI."""

from types import SimpleNamespace

import pytest

from tests.eval.costs import (
    COST_THRESHOLD_USD,
    MeteredLLM,
    MissingUsageError,
    Usage,
    average_cost,
    check_average_cost,
)


class _LLM:
    def __init__(self, *usages):
        self._usages = list(usages)

    def chat(self, messages):
        usage = self._usages.pop(0)
        raw = SimpleNamespace(
            usage=usage and SimpleNamespace(prompt_tokens=usage[0], completion_tokens=usage[1])
        )
        return SimpleNamespace(raw=raw)


def test_suma_las_llamadas_de_una_pregunta_y_reinicia_para_la_siguiente():
    llm = MeteredLLM(_LLM((100, 10), (200, 20), (50, 5)))

    llm.chat([])
    llm.chat([])
    first = llm.take(embedding_tokens=7)
    llm.chat([])
    second = llm.take(embedding_tokens=3)

    assert first == Usage(input_tokens=300, output_tokens=30, embedding_tokens=7)
    assert second == Usage(input_tokens=50, output_tokens=5, embedding_tokens=3)


def test_costo_igual_al_calculo_a_mano():
    usage = Usage(input_tokens=1_000_000, output_tokens=1_000_000, embedding_tokens=1_000_000)

    assert usage.cost_usd == pytest.approx(0.15 + 0.60 + 0.02)


def test_una_respuesta_sin_usage_no_cuenta_como_gratis():
    with pytest.raises(MissingUsageError):
        MeteredLLM(_LLM(None)).chat([])


def test_el_promedio_de_cero_preguntas_es_cero():
    assert average_cost([]) == 0


@pytest.mark.parametrize("average", [0.004999, COST_THRESHOLD_USD])
def test_dentro_del_umbral(average):
    check_average_cost([average])


def test_sobre_el_umbral_falla_mostrando_promedio_y_umbral():
    with pytest.raises(AssertionError, match=r"0\.005001.*0\.005"):
        check_average_cost([0.005001])


def test_cuenta_el_promedio_y_no_cada_pregunta():
    check_average_cost([0.008, 0.001])
