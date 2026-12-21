"""Las métricas de DeepEval sobre una respuesta."""

import logging

from tests.eval.checks import METRIC_THRESHOLD

JUDGE_MODEL = "gpt-4.1"
# Sin límite, el juez puede enumerar "verdades" del contexto hasta agotar el tiempo de espera.
_TRUTHS_LIMIT = 30
# El juez a veces agota el tiempo o corta su respuesta (LengthFinishReasonError) sin motivo aparente.
_ATTEMPTS = 4
logger = logging.getLogger(__name__)


def measure(
    question: str, answer: str, expected: str, context: list[str]
) -> dict[str, tuple[float | None, float, str | None]]:
    """Por métrica, (puntaje, costo del juez, explicación); puntaje None si no se evaluó."""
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
        results[name] = measure_with_retry(
            name,
            lambda: metric_class(
                threshold=METRIC_THRESHOLD,
                model=JUDGE_MODEL,
                async_mode=False,
                include_reason=True,
                **options,
            ),
            case,
        )
    return results


def measure_with_retry(name: str, create_metric, case) -> tuple[float | None, float, str | None]:
    for _ in range(_ATTEMPTS):
        metric = create_metric()
        try:
            metric.measure(case, _show_indicator=False)
            return metric.score, metric.evaluation_cost or 0.0, metric.reason
        except Exception as error:
            logger.error("DeepEval no pudo medir %s (%s)", name, type(error).__name__)
    return None, 0.0, None
