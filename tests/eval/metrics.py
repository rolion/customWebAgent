"""Las métricas de DeepEval sobre una respuesta."""

import logging

from tests.eval.checks import METRIC_THRESHOLD

JUDGE_MODEL = "gpt-4o-mini"
# Sin límite, el juez puede enumerar "verdades" del contexto hasta agotar el tiempo de espera.
_TRUTHS_LIMIT = 30
logger = logging.getLogger(__name__)


def measure(
    question: str, answer: str, expected: str, context: list[str]
) -> dict[str, tuple[float | None, float]]:
    """Por métrica, (puntaje, costo del juez); puntaje None si no se pudo evaluar."""
    from deepeval.metrics import (
        AnswerRelevancyMetric,
        ContextualRecallMetric,
        FaithfulnessMetric,
    )
    from deepeval.test_case import LLMTestCase

    case = LLMTestCase(
        input=question,
        actual_output=answer,
        expected_output=expected,
        retrieval_context=context,
    )
    results = {}
    for name, metric_class, options in (
        ("faithfulness", FaithfulnessMetric, {"truths_extraction_limit": _TRUTHS_LIMIT}),
        ("answer_relevancy", AnswerRelevancyMetric, {}),
        ("contextual_recall", ContextualRecallMetric, {}),
    ):
        # Síncrono: Playwright ya tiene un bucle de eventos en marcha.
        metric = metric_class(
            threshold=METRIC_THRESHOLD,
            model=JUDGE_MODEL,
            async_mode=False,
            include_reason=False,
            **options,
        )
        try:
            metric.measure(case, _show_indicator=False)
            results[name] = (metric.score, metric.evaluation_cost or 0.0)
        except Exception as error:
            logger.error("DeepEval no pudo medir %s (%s)", name, type(error).__name__)
            results[name] = (None, 0.0)
    return results
