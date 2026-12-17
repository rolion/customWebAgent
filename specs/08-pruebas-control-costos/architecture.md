# Arquitectura: pruebas end-to-end, evaluación y control de costos

- **Especificación:** specs/08-pruebas-control-costos/spec.md
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `index.sync_index(data_dir, index_dir)` indexa una carpeta cualquiera en un índice cualquiera.
- `engine.Conversation(index, llm=...)` acepta el LLM y solo usa `llm.chat()`. `ask()` devuelve `respuesta` y `fuentes` con formato `ruta (p. N)`, donde N es el índice del PDF. No devuelve los chunks ni los tokens.
- `ui.build_ui(motor)` arma la interfaz; `app._crear_motor(index, llm)` la conecta al motor. `app.py` usa carpetas fijas.
- `pytest.ini` excluye `integration`. La suite por defecto: 504 pruebas pasan, 7 deseleccionadas, en 140 s.
- `data/*` está ignorado salvo los `ejemplo.*`.
- `deepeval` 4.3.7 y `pytest-playwright` 0.10.0 resuelven sin cambiar las versiones fijadas (`pip --dry-run`; no probados en ejecución).

## 2. Arquitectura propuesta
Todo vive en `tests/eval/`; el código de `src/` solo cambia si la evaluación lo exige.

```mermaid
flowchart LR
  PDF[data/computer-history.pdf] --> IDX[índice temporal]
  GS[tests/golden_set.json] --> RUN[corrida del golden set]
  IDX --> RUN
  RUN -->|LLM envuelto| METER[tokens y costo]
  RUN --> CHK[recuperación, citas, comportamiento]
  RUN --> DE[DeepEval]
  IDX --> UI[build_ui en puerto libre] --> PW[Playwright] --> DE
  METER --> REP[informe local]
  CHK --> REP
  DE --> REP
```

- **Corrida compartida:** un fixture de sesión responde cada pregunta una sola vez; las pruebas de citas, comportamiento, DeepEval y costo leen ese resultado.
- **Medidor:** un envoltorio del LLM con `chat()` que acumula `usage` de cada respuesta (incluye la reescritura si la hubiera); el embedding de la pregunta se cuenta con el tokenizador.
- **Contexto para DeepEval:** los chunks salen de `index.as_retriever(similarity_top_k=TOP_K)` con la misma pregunta, que es lo que usa el motor cuando no hay historial.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `data/computer-history.pdf`, `.gitignore` | Versionar el libro (excepción) | RF-02 |
| `tests/golden_set.json` | Golden set de la tarjeta, con el campo de archivo fuente | RF-01 |
| `tests/eval/golden.py` | Cargar y validar el set; convertir página impresa a índice | RF-01, RF-04 |
| `tests/eval/costs.py` | Medidor de tokens, precios y umbral | RF-08 |
| `tests/eval/conftest.py` | Índice temporal, corrida compartida, informe | RF-03 a RF-08 |
| `tests/eval/test_retrieval.py`, `test_answers.py`, `test_deepeval.py`, `test_e2e.py` | Pruebas de evaluación | RF-03 a RF-08 |
| `tests/test_golden_set.py`, `tests/test_eval_costs.py` | Pruebas sin API key del JSON, la conversión y el cálculo | RF-01, RF-08, RF-09 |
| `pytest.ini` | Marker `eval`; excluirlo por defecto | RF-09 |
| `requirements-eval.txt` | `deepeval`, `pytest-playwright` | RF-06, RF-07 |
| `.gitignore`, `README.md` | Ignorar el informe; documentar comandos, costo, atribución y revisión del dashboard | RF-02, RF-09 |
| `src/webagent/engine.py` | Solo si q11 u otra pregunta no pasa: ajustar el prompt | RF-05 |

## 4. Datos e integraciones
- `golden_set.json`: el del comentario, más `"file": "computer-history.pdf"` en cada `source`.
- Informe: `eval_report.json` en la raíz, ignorado por git.
- Comandos: `pytest` (sin costo), `pytest -m integration`, `pytest -m eval` (gasta crédito).

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| Medir tokens envolviendo el LLM en las pruebas | Registrar en `engine.py`; callbacks de LlamaIndex | No toca la app y da los tokens reales de OpenAI |
| Índice temporal con solo el libro | Usar `chroma_db/` | Reproducible; no mezcla documentos personales |
| La prueba e2e levanta `build_ui` | Lanzar `app.py` | `app.py` indexa toda `data/` en el índice real |
| `requirements-eval.txt` aparte | Todo en `requirements.txt` | La app no necesita DeepEval ni Playwright |
| Marker `eval` propio | Reutilizar `integration` | La evaluación es más lenta y cara |

## 6. Riesgos
- **Variación del modelo:** una pregunta límite puede pasar o fallar según la corrida. Mitigación: `temperature=0` y umbrales 8 de 10.
- **DeepEval como plugin de pytest:** puede cargar `.env` o enviar telemetría y afectar la suite por defecto. Desactivarlo allí y verificar `tests/test_offline.py`.
- **Playwright y asyncio:** las métricas deben correr en modo síncrono para no chocar con el bucle de Playwright.
- **Extracción del PDF:** el texto trae palabras partidas ("th e", "sin gle"), que pueden bajar métricas o comprobaciones literales.
- **Ajustar el prompt** puede romper pruebas del motor existentes o el caso "No lo sé".
- La evaluación necesita `.env` en el worktree y descargar Chromium (`playwright install chromium`).

## 7. Plan de implementación
1. Versionar el PDF y crear `golden_set.json` con su validación (CA-01, CA-02).
2. Markers y dependencias (CA-12, CA-13).
3. Medidor de costo con pruebas unitarias (CA-10, CA-11).
4. Índice temporal, corrida compartida, recuperación y citas (CA-03, CA-04).
5. Comportamiento y DeepEval (CA-05 a CA-08).
6. Playwright (CA-09).
7. Correr la evaluación, ajustar el motor si hace falta y documentar.
