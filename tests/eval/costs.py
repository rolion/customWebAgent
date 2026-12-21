"""Tokens y costo estimado de cada pregunta."""

from dataclasses import dataclass

# US$ por millón de tokens de gpt-4o-mini y text-embedding-3-small.
# Si OpenAI cambia los precios, actualizar aquí.
INPUT_USD_PER_MILLION = 0.15
OUTPUT_USD_PER_MILLION = 0.60
EMBEDDING_USD_PER_MILLION = 0.02
COST_THRESHOLD_USD = 0.005


class MissingUsageError(Exception):
    pass


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    embedding_tokens: int

    @property
    def cost_usd(self) -> float:
        return (
            self.input_tokens * INPUT_USD_PER_MILLION
            + self.output_tokens * OUTPUT_USD_PER_MILLION
            + self.embedding_tokens * EMBEDDING_USD_PER_MILLION
        ) / 1_000_000


class MeteredLLM:
    """Un LLM que acumula los tokens que OpenAI dice haber usado."""

    def __init__(self, llm):
        self._llm = llm
        self._input_tokens = 0
        self._output_tokens = 0

    def chat(self, messages):
        response = self._llm.chat(messages)
        usage = getattr(response.raw, "usage", None)
        if usage is None:
            raise MissingUsageError("La respuesta del modelo no informa los tokens usados.")
        self._input_tokens += usage.prompt_tokens
        self._output_tokens += usage.completion_tokens
        return response

    def take(self, embedding_tokens: int) -> Usage:
        """Lo gastado desde la última vez."""
        usage = Usage(self._input_tokens, self._output_tokens, embedding_tokens)
        self._input_tokens = self._output_tokens = 0
        return usage


def average_cost(costs: list[float]) -> float:
    return sum(costs) / len(costs) if costs else 0.0


def check_average_cost(costs: list[float]) -> None:
    average = average_cost(costs)
    assert average <= COST_THRESHOLD_USD, (
        f"Costo promedio por pregunta US$ {average:.6f}, "
        f"sobre el umbral de US$ {COST_THRESHOLD_USD}."
    )
