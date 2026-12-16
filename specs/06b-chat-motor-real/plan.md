# Plan: conectar el chat al motor real

| # | Tarea | Archivos | Pruebas | Cubre |
|---|-------|----------|---------|-------|
| [x] 1 | `Conversation` admite un historial inicial | `src/webagent/engine.py` | `tests/test_engine.py`: reformula con el historial dado y respeta los 5 turnos | CA-02 |
| [ ] 2 | La interfaz entrega los turnos visibles al motor y registra solo el tipo de error | `src/webagent/ui.py`, `src/webagent/fake_engine.py` | `tests/test_ui.py`, `tests/test_ui_app.py`: repregunta, deshacer y reintentar, turno con error, dos conversaciones, log sin detalle | CA-02 a CA-05, CA-07 |
| [ ] 3 | `app.py` conecta el motor real | `app.py`, `README.md` | `tests/test_app.py`: respuesta con LLM falso por HTTP, `TOP_K` inválido no abre el chat | CA-01, CA-06 |

CA-01 con la API real gasta crédito: solo se comprueba a mano si lo autorizas.
