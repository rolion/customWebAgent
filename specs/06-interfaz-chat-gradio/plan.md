# Plan de implementación: Interfaz de chat en Gradio

- **Especificación:** [spec.md](spec.md)
- **Estado:** Aprobado

## Rama
`feat/06-interfaz-chat-gradio`, creada desde `spec/06-interfaz-chat-gradio` para no duplicar los documentos del PR 4.

## Pruebas
Todas corren con `pytest`, sin API key ni red externa; ninguna lleva el marcador `integration`, que el proyecto reserva para llamadas reales a OpenAI.

Los casos `e2e` se automatizan contra la app levantada en un puerto local con `gradio_client` (incluido con Gradio) o contra los eventos de `ChatInterface`. Lo que solo se ve en el navegador (avisos, burbujas, pestañas, reintentar) se comprueba a mano y lo revisa `qa`. No se agrega Playwright.

## Tareas
| # | Tarea | Archivos | Casos | Criterios |
|---|-------|----------|-------|-----------|
| [x] 1 | Motor falso | `src/webagent/fake_engine.py`, `tests/test_fake_engine.py` | CP-33, 34, 35 | CA-09 |
| [x] 2 | `responder`: contrato y formato de fuentes | `src/webagent/ui.py`, `tests/test_ui.py` | CP-05, 06, 07, 08, 12, 14, 30, 31, 43, 44 | CA-02, CA-03, CA-08 |
| [x] 3 | `responder`: errores del motor y registro | ídem | CP-25, 26, 28 | CA-06, CA-07 |
| [x] 4 | Validación de vacío y longitud | ídem | CP-20, 41 | CA-05, CA-12 |
| [x] 5 | `build_ui` según el diseño | `src/webagent/ui.py`, `tests/test_ui_app.py` | CP-10, 11, 13, 15, 16, 17, 18, 19, 21, 22, 23, 24, 27, 29, 32, 36, 42 | CA-02 a CA-08, CA-12 |
| [x] 6 | Arranque desde `app.py` | `app.py`, `tests/test_app.py` | CP-01, 03, 04, 37, 38, 39, 40 | CA-01, CA-10, CA-11 |
| [x] 7 | README y revisión en el navegador | `README.md` | CP-02, 09 (visuales) y la parte manual de los e2e | CA-01 a CA-08, CA-12 |
