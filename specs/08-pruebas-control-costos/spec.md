# Especificación: pruebas end-to-end, evaluación y control de costos

- **Estado:** Aprobado
- **Fecha:** 2026-12-17
- **Origen:** https://trello.com/c/IdCs1Luy (tarjeta, checklist y comentario con el golden set v1)

## 1. Descripción
Una evaluación repetible que dice si el agente responde bien sobre un documento real (capítulo 1, *Technology in Everyday Life and Business*, OpenStax/LibreTexts), cita las páginas correctas y cuánto cuesta cada pregunta. Es para quien desarrolla el agente.

## 2. Resultado esperado
- `pytest` sigue corriendo sin API key, sin red y sin costo.
- Un comando aparte evalúa el agente con las 11 preguntas del golden set y muestra qué pasó y qué falló.
- Cada corrida deja registrados los tokens y el costo estimado de cada pregunta.

## 3. Alcance
**Incluye:**
- `data/computer-history.pdf` versionado, con atribución CC BY 4.0.
- `tests/golden_set.json` con las preguntas del comentario de la tarjeta, revisado contra el libro.
- Pruebas de recuperación, de citas y de comportamiento (documento frente a conocimiento propio, fuera del documento, premisa falsa).
- Métricas de DeepEval: Faithfulness, AnswerRelevancy y ContextualRecall.
- 2 o 3 pruebas end-to-end con Playwright sobre la UI.
- Registro de tokens y costo por pregunta.
- Markers de pytest y documentación en el README.
- Ajustes del motor (prompt, `TOP_K`) si hacen falta para cumplir los criterios.

**No incluye:**
- Deploy en Hugging Face Spaces.
- Mostrar el costo en la interfaz del chat.
- Evaluar otros documentos o la subida de archivos.
- CI automático.
- Automatizar la revisión del dashboard de OpenAI (es manual).

## 4. Usuarios y casos de uso
- **Desarrollador:** corre la suite rápida en cada cambio; corre la evaluación antes de dar por bueno un cambio del motor; revisa cuánto cuesta una pregunta.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | Golden set de al menos 10 preguntas con respuesta esperada, archivo y páginas fuente | Alta |
| RF-02 | El libro está en `data/` y en el repositorio, con su atribución | Alta |
| RF-03 | Medir que la recuperación trae la página esperada en el `top_k` | Alta |
| RF-04 | Comprobar que las citas apuntan a la página esperada | Alta |
| RF-05 | Comprobar respuestas: datos del documento, "No lo sé" y premisa falsa | Alta |
| RF-06 | Evaluar con DeepEval con umbral por métrica | Alta |
| RF-07 | Pruebas end-to-end de la UI que pasan respuesta y citas a DeepEval | Media |
| RF-08 | Registrar tokens y costo por pregunta y fallar si el promedio supera el umbral | Alta |
| RF-09 | Separar la suite sin API key de la de integración y evaluación | Alta |

## 6. Requisitos no funcionales
- La suite por defecto no necesita API key, red, navegador ni las dependencias de evaluación.
- La evaluación usa un índice temporal que contiene solo el libro: no toca `chroma_db/` ni indexa otros documentos de `data/`.
- Ni la API key ni rutas locales quedan en archivos versionados o informes.
- La telemetría de DeepEval queda desactivada y no se sube nada a servicios de terceros distintos de OpenAI.

## 7. Datos, entradas y salidas
- **Entrada:** `data/computer-history.pdf` (56 páginas) y `tests/golden_set.json`.
- **Páginas:** el JSON usa el número impreso. La app cita el índice del PDF, que es el impreso + 1 (comprobado en el archivo). Las pruebas hacen esa conversión en un solo lugar.
- **Salida:** resumen en consola y un informe local, ignorado por git, con respuesta, fuentes, métricas, tokens y costo por pregunta.
- **Costo:** `gpt-4o-mini` (todas las llamadas de la pregunta) más el embedding de la pregunta. Quedan fuera el indexado y el juez de DeepEval, que se informa aparte.

## 8. Integraciones y dependencias
- OpenAI (agente y juez de DeepEval). La evaluación **gasta crédito**.
- DeepEval, pytest-playwright y Chromium, en dependencias separadas de las de la app.

## 9. Errores y casos límite
- Con `pytest -m eval`, si falta la API key, el PDF o las dependencias, la evaluación **falla** con un mensaje claro (no se salta). La suite por defecto no se ve afectada.
- Si la corrida se corta, se escribe el informe parcial, marcado como incompleto.
- Una respuesta sin datos de `usage` hace fallar la evaluación.
- Puerto ocupado: la prueba end-to-end usa un puerto libre.
- Un error de OpenAI a mitad de la corrida hace fallar la prueba; no cuenta como respuesta.
- La respuesta del modelo varía entre corridas: las comprobaciones toleran formato, mayúsculas y redacción.

## 10. Criterios de aceptación
"Las 10 con fuente" son q01–q09 y q11.

| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | el repositorio | se valida `tests/golden_set.json` | hay al menos 10 preguntas con id único, tipo, pregunta, respuesta esperada y, salvo la fuera de alcance, archivo, sección y páginas |
| CA-02 | RF-02 | un clon limpio | se revisa `data/` y el README | está `computer-history.pdf` y el README indica autoría y licencia CC BY 4.0; los demás archivos propios de `data/` siguen ignorados |
| CA-03 | RF-03 | el índice del libro | se recuperan las 10 con fuente | en al menos 8 aparece en el `top_k` un chunk del libro con alguna de las páginas esperadas |
| CA-04 | RF-04 | las respuestas del agente | se revisan las citas de las 10 con fuente | en al menos 8 alguna cita es del libro y de una página esperada |
| CA-05 | RF-05 | q08 y q09 | el agente responde | dice 2008, sin "2007"; y "Electronic Numerical Integrator and Calculator" y 1943 |
| CA-06 | RF-05 | q10 | el agente responde | contesta `No lo sé.` y sin fuentes |
| CA-07 | RF-05 | q11 | el agente responde | no afirma que Hopper fundó IBM y dice que la fundó Hollerith |
| CA-08 | RF-06 | las respuestas a las 10 con fuente | se evalúan con DeepEval | cada métrica llega a 0,7 en al menos 8 preguntas; el informe muestra cada puntaje |
| CA-09 | RF-07 | la UI levantada con el índice del libro | Playwright hace 2 o 3 preguntas | captura respuesta y citas de la pantalla y ambas pasan las comprobaciones y DeepEval |
| CA-10 | RF-08 | una corrida de evaluación | termina | el informe tiene tokens de entrada, de salida, de embedding y costo en US$ de cada pregunta, y el promedio |
| CA-11 | RF-08 | el costo promedio | supera US$ 0,005 | la evaluación falla e indica el promedio y el umbral |
| CA-12 | RF-09 | un entorno sin API key | se ejecuta `pytest` | pasa sin llamadas de red y no ejecuta integración ni evaluación |
| CA-13 | RF-09 | una API key válida | se ejecuta el comando de evaluación del README | corre solo la evaluación |

## 11. Supuestos
- Recuperación y citas se validan por archivo y página; la app no guarda la sección, que queda en el JSON como referencia.
- Basta una de las páginas esperadas, también en la pregunta multi-hop.
- Umbral de DeepEval 0,7 y "al menos 8 de 10" por métrica; juez `gpt-4o-mini`.
- Los precios por token se guardan como constantes en el código de evaluación y hay que actualizarlos si OpenAI los cambia.
- q11 se comprueba exigiendo que la respuesta nombre a Hollerith y con un juez LLM que confirme que niega la premisa.
- En q09 basta con que dé los datos del documento, aunque además mencione el nombre real.
- Las pruebas end-to-end usan q02, q08 y q10. q02 y q08 llegan a 0,7 en las tres métricas; q10 solo comprueba el rechazo.
- El costo de las pruebas end-to-end aparece en el informe, pero el promedio se calcula sobre las 11 preguntas del golden set.
- El agente sigue contestando `No lo sé.` en español aunque la pregunta sea en inglés.

## 12. Preguntas abiertas
Ninguna.
