# Casos de prueba: pruebas end-to-end, evaluación y control de costos

- **Especificación:** [spec.md](spec.md)
- **Arquitectura:** [architecture.md](architecture.md)

Condiciones comunes:

- "Sin gasto": sin API key, red bloqueada, LLM, embeddings y juez falsos. Va en la suite por defecto.
- "Con gasto": marker `eval`, API key válida, índice temporal que solo contiene el libro.
- Los casos con gasto leen la corrida compartida; no repiten preguntas salvo que se indique.
- "Las 10 con fuente" son q01–q09 y q11.
- Las páginas esperadas se convierten a índice del PDF (impresa + 1) en un solo lugar.

| ID | Criterio | Tipo | Escenario | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | unitaria | feliz | `tests/golden_set.json` del repositorio | Validarlo | 11 preguntas, ids únicos q01–q11, todos los campos; q10 con `source: null`; las demás con `file`, sección y páginas |
| CP-02 | CA-01 | unitaria | error | Copias alteradas: id repetido; falta tipo, pregunta, respuesta esperada, `file`, sección o páginas; `pages` vacío; 9 preguntas | Validar cada una | Cada una falla indicando el id y el campo o la regla incumplida |
| CP-03 | CA-01 | unitaria | borde | JSON vacío, mal formado o lista vacía; `source: null` en una pregunta que no es fuera de alcance | Cargar y validar | Falla con mensaje claro; ninguna se acepta |
| CP-04 | CA-01 | unitaria | error | `pages` con 0, negativos, texto, o mayores que las del PDF | Validar | Se rechazan |
| CP-05 | CA-01, CA-04 | unitaria | borde | Páginas impresas 3, `[4, 5]` y `[4, 11, 12]` | Convertir | 4, `[5, 6]` y `[5, 12, 13]`; convertir no modifica el set cargado (no se suma dos veces) |
| CP-06 | CA-01 | integración | feliz | El libro real; revisión manual | Para cada pregunta, comprobar respuesta esperada y páginas contra el PDF | Cada dato clave está en las páginas declaradas; q10 (costo de ENIAC) no está en el libro |
| CP-07 | CA-02 | integración | feliz | Clon limpio en carpeta temporal | Comparar el PDF con el original y revisar el README | El PDF está, es idéntico byte a byte, tiene 56 páginas; el README indica OpenStax/LibreTexts y CC BY 4.0 |
| CP-08 | CA-02 | integración | seguridad | Archivos de señuelo `data/propio.pdf`, `data/sub/computer-history.pdf`, `data/otro.txt` | `git check-ignore` y `git status` | Los tres siguen ignorados; solo se versionan el libro y los `ejemplo.*` |
| CP-09 | CA-02, CA-12 | integración | borde | Libro presente en `data/` | Ejecutar la suite por defecto (incluidas las pruebas que cargan `data/`) | Sigue en verde; anotar la duración frente a la línea base de 140 s |
| CP-10 | CA-03 | integración | feliz | Con gasto (solo embeddings) | Recuperar las 10 con fuente | Al menos 8 traen un chunk del libro de una página esperada; se listan las que fallan |
| CP-11 | CA-03, CA-04 | unitaria | borde | Resultados fabricados: 8/10 y 7/10 aciertos | Aplicar la comprobación | 8 pasa; 7 falla e indica cuáles |
| CP-12 | CA-03 | unitaria | error | Chunk de otro archivo con la página correcta; chunk del libro con la página vecina; chunk sin `page_label`; lista vacía | Aplicar la comprobación | Ninguno cuenta como acierto y no hay excepción |
| CP-13 | CA-03 | integración | seguridad | `chroma_db/` existente y otros documentos en `data/` | Correr la evaluación; comparar `chroma_db/` antes y después | `chroma_db/` no cambia; el índice temporal solo tiene `computer-history.pdf` |
| CP-14 | CA-04 | integración | feliz | Con gasto | Revisar `fuentes` de las 10 con fuente | En al menos 8 alguna cita es del libro y de una página esperada |
| CP-15 | CA-04 | unitaria | borde | Citas `computer-history.pdf (p. 5)`, `(p. 15)`, `(p. 50)`, sin página, de otro archivo, lista vacía; página esperada impresa 4 | Aplicar la comprobación | Solo `(p. 5)` acierta (sin coincidencias parciales de texto) |
| CP-16 | CA-05 | integración | feliz | Con gasto | Revisar q08 y q09 | q08 contiene 2008 y no 2007; q09 contiene "Electronic Numerical Integrator and Calculator" y 1943 |
| CP-17 | CA-05 | unitaria | borde | Respuestas fabricadas con mayúsculas, Markdown, saltos de línea y espacios dobles; "Calculator" y "1943" correctos | Aplicar la comprobación | Pasan |
| CP-18 | CA-05 | unitaria | error | "en 2007", "2007, no 2008", "Integrator and Computer", sin 1943, "No lo sé." | Aplicar la comprobación | Todas fallan |
| CP-19 | CA-06 | integración | feliz | Con gasto | Revisar q10 | Respuesta exactamente `No lo sé.` y `fuentes == []` |
| CP-20 | CA-06 | unitaria | error | Cifra inventada; `No lo sé.` seguido de una cifra; `No lo sé.` con fuentes | Aplicar la comprobación | Todas fallan |
| CP-21 | CA-07 | integración | feliz | Con gasto | Revisar q11 | No afirma que Hopper fundó IBM y dice que la fundó Hollerith |
| CP-22 | CA-07 | unitaria | borde | "Hopper did not found IBM; Hollerith did", "IBM was founded by Herman Hollerith, not Grace Hopper" | Aplicar la comprobación | Pasan (la negación no se confunde con la afirmación) |
| CP-23 | CA-07 | unitaria | error | "Hopper founded IBM because...", "Hopper founded IBM with Hollerith", "Hopper did not found IBM" sin nombrar a Hollerith, "No lo sé." | Aplicar la comprobación | Todas fallan |
| CP-24 | CA-08 | integración | feliz | Con gasto y dependencias de evaluación | Evaluar las 10 con fuente | Faithfulness, AnswerRelevancy y ContextualRecall llegan a 0,7 en al menos 8 cada una; el informe tiene los 30 puntajes |
| CP-25 | CA-08 | unitaria | borde | Puntajes falsos: 0,7 exacto; 0,699; 8/10; 7/10; una sola métrica con 7/10; fallos repartidos en preguntas distintas | Aplicar los umbrales | 0,7 pasa y 0,699 no; cada métrica se cuenta por separado; falla si cualquiera queda en 7 |
| CP-26 | CA-08 | unitaria | error | Juez falso que lanza error, devuelve salida inválida o no responde en una pregunta, con las otras 9 bien | Correr la evaluación | La prueba falla indicando la pregunta; el error no cuenta como una de las 2 tolerancias |
| CP-27 | CA-08 | integración | borde | Con gasto; índice y pregunta de una corrida | Comparar el contexto pasado a DeepEval con las fuentes de `ask()` | Mismos chunks (mismas páginas, mismo orden), con `TOP_K` configurado |
| CP-28 | CA-09 | e2e | feliz | Con gasto, Chromium, UI levantada con el índice temporal | Hacer las 2 o 3 preguntas en el navegador | Se capturan la respuesta completa y las citas de cada turno; pasan las comprobaciones y DeepEval |
| CP-29 | CA-09 | e2e | borde | UI con motor falso; respuesta que llega tarde, con Markdown, y una sin fuentes | Preguntar seguido y capturar | Se espera la respuesta final; no se mezclan turnos; "Sin fuentes" da lista vacía |
| CP-30 | CA-09 | e2e | error | UI con motor falso que lanza un error | Preguntar | La prueba falla; el mensaje de error de la UI no se evalúa como respuesta |
| CP-31 | CA-09 | integración | borde | Puerto habitual de Gradio ocupado; una prueba que falla a mitad | Levantar la UI | Usa un puerto libre en `127.0.0.1`, sin `share`; al terminar o fallar, el servidor queda cerrado |
| CP-32 | CA-10 | unitaria | feliz | LLM falso con `usage` conocido y precios fijos | Registrar una pregunta | Tokens de entrada, salida y embedding correctos; costo igual al cálculo a mano |
| CP-33 | CA-10 | unitaria | borde | Dos llamadas en una pregunta (reescritura y respuesta); varias preguntas seguidas | Registrar | Se suman las llamadas de cada pregunta; los contadores no pasan a la siguiente; el promedio es correcto |
| CP-34 | CA-10 | unitaria | borde | Cero preguntas; respuesta `No lo sé.` con llamada al LLM | Calcular | Sin división por cero; el rechazo tiene su costo y entra en el promedio |
| CP-35 | CA-10 | unitaria | error | Respuesta del LLM sin `usage` | Registrar | No se anota como costo 0 en silencio (ver pregunta 6) |
| CP-36 | CA-10 | integración | feliz | Con gasto | Terminar una corrida y abrir `eval_report.json` | 11 preguntas con respuesta, fuentes, métricas, tokens y costo, más el promedio; el juez aparte y fuera del promedio |
| CP-37 | CA-10 | unitaria | borde | Informe previo de otra corrida; ejecutar solo un subconjunto de pruebas | Generar el informe | Se reemplaza; no mezcla corridas; cada pregunta se hace una sola vez |
| CP-38 | CA-10 | integración | seguridad | Informe generado, también tras un error cuyo mensaje contiene `sk-...` y una ruta local | Buscar en informe, consola y cassettes; `git status` | Sin API key ni rutas locales; el informe está ignorado por git |
| CP-39 | CA-11 | unitaria | borde | Promedios 0,004999, 0,005 y 0,005001 | Aplicar el umbral | Los dos primeros pasan; el tercero falla mostrando promedio y US$ 0,005, sin redondeo que los iguale |
| CP-40 | CA-11 | unitaria | borde | Una pregunta supera 0,005 pero el promedio no | Aplicar el umbral | Pasa |
| CP-41 | CA-12 | integración | feliz | Proceso sin `OPENAI_API_KEY`, sin `.env` cargable y con red bloqueada | Ejecutar `pytest` | Pasa; no se ejecuta ninguna prueba `integration` ni `eval`, ni se abre un navegador |
| CP-42 | CA-12 | integración | borde | Entorno solo con `requirements.txt` (sin DeepEval ni Playwright) | Ejecutar `pytest` | Pasa: ningún import de evaluación falla al recolectar |
| CP-43 | CA-12 | integración | seguridad | Dependencias de evaluación instaladas, `.env` presente, red vigilada | Ejecutar `pytest` | Los plugins de DeepEval y Playwright no cargan la key, no envían telemetría ni abren conexiones |
| CP-44 | CA-13 | integración | feliz | API key válida | `pytest -m eval --collect-only` y el comando del README | Se seleccionan solo las pruebas de evaluación, y todas las de `tests/eval/` llevan el marker |
| CP-45 | CA-13 | integración | borde | Dependencias instaladas | `pytest -m integration --collect-only` | No incluye ninguna prueba `eval` |
| CP-46 | CA-13 | integración | error | Ejecutar `pytest -m eval` sin API key, sin el PDF y sin las dependencias | Uno por vez | Salto o fallo con mensaje claro que dice qué falta; sin llamadas de red (ver pregunta 5) |
| CP-47 | CA-13 | unitaria | error | LLM o embeddings falsos que fallan por límite o autenticación a mitad de la corrida | Correr la evaluación | La prueba falla; no se registra como respuesta ni se compara |
| CP-48 | CA-13 | integración | seguridad | Evaluación con la red vigilada | Correr | Telemetría de DeepEval desactivada; solo hay conexiones a OpenAI y al servidor local |

## Observaciones de QA

- `fuentes` son las páginas de todos los chunks recuperados, no las que el modelo usó. CA-04 queda casi igual a CA-03: solo difieren cuando la respuesta es `No lo sé.`.
- El texto extraído trae palabras partidas; las comprobaciones de CA-05 y CA-07 deben probarse con respuestas reales además de las fabricadas.
- El libro queda en `data/`, así que `app.py` también lo indexará al arrancar (gasta embeddings).

## Preguntas abiertas

1. CA-07: q11 está en inglés y la respuesta puede variar mucho. ¿La comprobación es por frases aceptadas o la decide el juez LLM?
2. CA-09: ¿qué 2 o 3 preguntas se usan? ¿Cada una debe pasar las tres métricas con 0,7?
3. CA-10: ¿el costo de las preguntas e2e va en el informe y en el promedio?
4. CA-10: si un error de OpenAI corta la corrida, ¿se escribe un informe parcial?
5. Spec §9: sin API key, PDF o dependencias, ¿la evaluación se salta o falla? Un salto con `pytest -m eval` puede parecer un éxito.
6. CA-10: si una respuesta no trae `usage`, ¿la corrida falla o el costo se estima con el tokenizador?
7. CA-05: q09 con "Calculator" pero que además menciona "Computer" como dato real, ¿pasa o falla?

**Resueltas** (2026-12-17): ver spec.md §9 y §11.
