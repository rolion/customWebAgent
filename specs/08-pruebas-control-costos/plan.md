# Plan de implementación

Rama: `feat/08-pruebas-control-costos`. Cada tarea: prueba que falla, implementación, suite completa y commit.

| # | Tarea | Archivos | Casos | Criterios |
|---|-------|----------|-------|-----------|
| [x] 1 | Libro versionado y atribución | `.gitignore`, `data/computer-history.pdf`, `README.md` | CP-07 a CP-09 | CA-02 |
| [x] 2 | Golden set, carga, validación y conversión de páginas; revisión contra el libro | `tests/golden_set.json`, `tests/eval/golden.py`, `tests/test_golden_set.py` | CP-01 a CP-06 | CA-01 |
| [x] 3 | Marker `eval`, dependencias aparte y aislamiento de los plugins en la suite por defecto | `pytest.ini`, `requirements-eval.txt`, `tests/test_eval_isolation.py` | CP-41 a CP-45 | CA-12, CA-13 |
| [x] 4 | Medidor de tokens, costo y umbral | `tests/eval/costs.py`, `tests/test_eval_costs.py` | CP-32 a CP-35, CP-39, CP-40 | CA-10, CA-11 |
| [x] 5 | Comprobaciones de recuperación, citas y respuestas (funciones puras) | `tests/eval/checks.py`, `tests/test_eval_checks.py` | CP-11, CP-12, CP-15, CP-17, CP-18, CP-20, CP-22, CP-23, CP-25 | CA-03 a CA-08 |
| [x] 6 | Índice temporal, corrida compartida, informe y requisitos previos | `tests/eval/run.py`, `tests/eval/conftest.py`, `tests/test_eval_run.py`, `.gitignore` | CP-26, CP-36 a CP-38, CP-46, CP-47 | CA-10, CA-13 |
| [x] 7 | Pruebas con gasto: recuperación, citas, comportamiento y DeepEval | `tests/eval/test_retrieval.py`, `test_answers.py`, `test_deepeval.py` | CP-10, CP-13, CP-14, CP-16, CP-19, CP-21, CP-24, CP-27, CP-48 | CA-03 a CA-08 |
| [x] 8 | End-to-end con Playwright (q02, q08, q10) | `tests/eval/browser.py`, `test_e2e.py`, `test_e2e_ui.py` | CP-28 a CP-31 | CA-09 |
| [x] 9 | Correr `pytest -m eval`, ajustar el prompt si hace falta y documentar comandos, costo y revisión del dashboard | `src/webagent/engine.py` (solo si falla), `README.md` | — | CA-03 a CA-13 |

Las pruebas con gasto se escriben en las tareas 7 y 8 y se ejecutan en la 9. CP-06 (revisión manual del golden set) se hace en la tarea 2.

## Cambios al motor acordados después de QA

Para estabilizar la evaluación, además del prompt:

- `TOP_K` por defecto pasa de 3 a 8: el dato de q05 sale en el puesto 7.
- Los fragmentos de un archivo se entregan al modelo en orden de lectura.
- Sin idioma elegido, las preguntas en inglés se detectan en código (`looks_english`).
