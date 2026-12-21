"""El reintento del juez, con métricas falsas."""

import pytest

from tests.eval.metrics import measure_with_retry


class _Metric:
    evaluation_cost = 0.001
    reason = "porque sí"

    def __init__(self, failures: list[bool]):
        self._failures = failures

    def measure(self, case, **options):
        if self._failures.pop(0):
            raise TimeoutError
        self.score = 0.9


@pytest.mark.parametrize(
    "failures, expected",
    [
        ([False], (0.9, 0.001, "porque sí")),
        ([True, False], (0.9, 0.001, "porque sí")),
        ([True, True, True, False], (0.9, 0.001, "porque sí")),
        ([True, True, True, True], (None, 0.0, None)),
    ],
)
def test_reintenta_hasta_cuatro_veces(failures, expected):
    assert measure_with_retry("m", lambda: _Metric(failures), case=None) == expected
