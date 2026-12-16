# Plan de implementación: Motor de preguntas con gpt-4o-mini

- **Especificación:** specs/05-motor-preguntas/spec.md
- **Rama:** `feat/05-motor-preguntas` (desde `spec/05-motor-preguntas`)

Cada tarea: prueba que falla, implementación mínima, refactor, toda la suite y commit.

| # | Tarea | Archivos | Casos de prueba | Criterios |
|---|-------|----------|-----------------|-----------|
| [x] 1 | `load_query_config()`: `TOP_K` y `top_k` | `config.py`, `test_config.py` | CP-07 a CP-09 (lectura y validación) | CA-02, CA-03 |
| [ ] 2 | Respuesta sin historial: `Conversation`, recuperación, prompt, errores de entrada | `engine.py`, `test_engine.py`, `engine_factory.py` | CP-01 a CP-06, CP-10, CP-12, CP-24 | CA-01 a CA-04, CA-08 |
| [ ] 3 | "No lo sé", respuesta vacía e índice vacío | `engine.py`, `test_engine.py` | CP-13 a CP-17 | CA-05, CA-06 |
| [ ] 4 | Fuentes con ruta y página | `engine.py`, `test_engine.py`, `test_engine_index.py` | CP-19 a CP-23 | CA-07 |
| [ ] 5 | Historial, reformulación, reinicio y fallos | `engine.py`, `test_engine.py` | CP-11, CP-18, CP-25 a CP-34 | CA-09 a CA-12 |
| [ ] 6 | Preguntas reales (marca `integration`) | `test_engine_integration.py` | CP-35 a CP-38 | CA-13, CA-14 |
| [ ] 7 | Fijar `llama-index-llms-openai==0.9.1`, `TOP_K` en `.env.example` y README | `requirements.txt`, `.env.example`, `README.md` | | RF-02 |

La tarea 6 llama a la API real de OpenAI con la key del `.env` del proyecto y gasta crédito (céntimos).
