"""Faithfulness, AnswerRelevancy y ContextualRecall sobre las preguntas con fuente."""

import pytest

from tests.eval.checks import check_metric_scores
from tests.eval.metrics import measure

pytestmark = pytest.mark.eval


def test_cada_metrica_llega_al_umbral(answers, report):
    scores: dict[str, dict[str, float | None]] = {}
    for name, answer in answers.items():
        if not answer.question.source:
            continue
        results = measure(
            answer.question.input,
            answer.respuesta,
            answer.question.expected_output,
            [chunk.text for chunk in answer.chunks],
        )
        for metric, (score, cost, reason) in results.items():
            scores.setdefault(metric, {})[name] = score
            report.add_metric(name, metric, score, reason=reason)
            report.add_judge_cost(cost)

    check_metric_scores(scores)
