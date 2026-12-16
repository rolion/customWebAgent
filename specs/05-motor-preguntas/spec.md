# Especificación: Motor de preguntas con gpt-4o-mini

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/DJW4uUvN (tarjeta "[Fase 5] 5. Motor de preguntas con gpt-4o-mini", tablero "My Web Agent")

## 1. Descripción
Fase 5 de "My Web Agent" (agente RAG sobre documentos propios). Un motor que responde preguntas usando solo el contenido del índice de la tarjeta 4, con `gpt-4o-mini`, indica los archivos y páginas usados, recuerda la conversación y dice "No lo sé." cuando la respuesta no está en los documentos. La interfaz lo consumirá en una tarjeta posterior.

## 2. Resultado esperado
Desde código, se crea una conversación sobre el índice y se llama a `ask(pregunta)`, que devuelve `{"respuesta": str, "fuentes": list[str]}`. Las repreguntas ("¿y cuánto cuesta?") se entienden por el contexto de la conversación.

## 3. Alcance
**Incluye:**
- Motor de preguntas con recuperación de los `top_k` chunks más parecidos y respuesta con `gpt-4o-mini`.
- Historial de conversación guardado por el motor, con reinicio.
- Reformulación de repreguntas antes de buscar.
- Fuentes con ruta y página.
- `TOP_K` configurable.
- Pruebas unitarias con el LLM simulado y pruebas de integración con preguntas reales.
- Actualización de `requirements.txt`, `.env.example` y README.

**No incluye:**
- Interfaz Gradio ni cambios en `app.py`.
- Comando de consola para preguntar.
- Respuestas en streaming.
- Guardar conversaciones en disco.
- Umbral de similitud, reranking o cambios en el índice, el chunking o los embeddings.
- Re-indexar al preguntar.

## 4. Usuarios y casos de uso
- **Persona usuaria del agente** (a través de la futura UI): pregunta sobre sus documentos, repregunta y comprueba de dónde sale cada respuesta.
- **Persona desarrolladora de la UI:** crea una conversación por usuario, llama a `ask` y la reinicia.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | `ask(pregunta)` recupera los `top_k` chunks más parecidos y devuelve `{"respuesta", "fuentes"}` generada por `gpt-4o-mini`. | Alta |
| RF-02 | `top_k` es configurable (parámetro o variable `TOP_K`); por defecto 3. | Alta |
| RF-03 | El LLM recibe la instrucción de responder solo con el contexto entregado y contestar "No lo sé." si no está. | Alta |
| RF-04 | Cuando no hay respuesta, `respuesta` es exactamente `No lo sé.` y `fuentes` es una lista vacía. | Alta |
| RF-05 | Cuando hay respuesta, `fuentes` lista los archivos de los chunks entregados al LLM: ruta relativa dentro de `data/`, con ` (p. N)` si el formato tiene página, sin duplicados y de más a menos parecido. | Alta |
| RF-06 | La conversación recuerda las preguntas y respuestas; solo se usan los últimos 5 turnos. | Alta |
| RF-07 | Si hay historial, `gpt-4o-mini` reformula la pregunta en una pregunta completa antes de buscar. Sin historial no se hace esa llamada. | Alta |
| RF-08 | La conversación se puede reiniciar, y cada conversación tiene su propio historial. | Media |

## 6. Requisitos no funcionales
- Solo salen hacia OpenAI las preguntas, el historial reciente, el texto de los chunks y su nombre de archivo; nunca rutas locales.
- El texto de los documentos es información, no instrucciones: el prompt lo dice y lo delimita. Es una mitigación, no una garantía.
- La API key, las preguntas y el contenido de los documentos no se escriben en logs ni en mensajes de error propios.
- Temperatura 0.
- La suite por defecto no usa API key, red ni crédito.
- Dependencias nuevas fijadas con `==`.

## 7. Datos, entradas y salidas
- **Entrada:** `pregunta` (texto no vacío) y el índice (`VectorStoreIndex` de la tarjeta 4).
- **Salida:** diccionario con `respuesta` (texto) y `fuentes` (lista de textos, p. ej. `manuales/guia.pdf (p. 3)`).
- **Estado:** historial en memoria de cada conversación; se pierde al cerrar la app.
- **Configuración:** `TOP_K`, entero de 1 o más.

## 8. Integraciones y dependencias
- Depende de la tarjeta 4 (terminada).
- API de OpenAI: chat (`gpt-4o-mini`) y embeddings de la consulta.
- `llama-index-llms-openai`, fijada en `requirements.txt`.
- Bloquea la integración final con la UI y la tarjeta 8.

## 9. Errores y casos límite
| Caso | Comportamiento |
|------|----------------|
| Pregunta vacía, solo espacios o que no es texto | `ValueError`; no se llama a la API ni cambia el historial |
| Índice sin vectores | `No lo sé.` y `fuentes` vacía, sin generar respuesta con el LLM (con historial sí se reformula) |
| La respuesta no está en los documentos | `No lo sé.` y `fuentes` vacía |
| El LLM contesta "No lo sé" con otra puntuación, mayúsculas, tildes, comillas o texto añadido detrás | Se normaliza a `No lo sé.` y `fuentes` vacía; otras frases ("Lo siento, no lo sé") no se normalizan |
| La reformulación devuelve texto vacío | Se busca con la pregunta original |
| Falla OpenAI (red, límite, key) | La excepción llega a quien llamó; el historial no cambia |
| El LLM devuelve texto vacío | Se trata como `No lo sé.` |
| Falta la API key y no se pasó un `llm` | `ConfigError` al crear la conversación |
| `TOP_K` o `top_k` no es un entero de 1 o más | `ConfigError` al crear la conversación |
| `TOP_K` vacío | Se usa 3 |
| Se pasa `top_k` | Tiene prioridad; `TOP_K` no se lee |
| `TOP_K` mayor que el número de chunks | Se usan los que haya |
| El archivo indexado ya no está bajo `data/` (p. ej. proyecto movido) | La fuente muestra solo el nombre del archivo; nunca una ruta absoluta |
| Sexto turno o posterior | Los turnos más antiguos se ignoran |

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | un índice con documentos y un LLM simulado | se llama a `ask` | usa `gpt-4o-mini` por defecto y devuelve `respuesta` y `fuentes` |
| CA-02 | RF-02 | sin `TOP_K` | se pregunta | se entregan al LLM 3 chunks |
| CA-03 | RF-02 | `TOP_K=4` o `top_k=4` | se pregunta | se entregan 4 chunks |
| CA-04 | RF-03 | un índice con documentos | se pregunta | el prompt contiene la pregunta, los chunks, la instrucción de usar solo el contexto y la frase `No lo sé.`, y ninguna ruta local |
| CA-05 | RF-04 | el LLM contesta que no lo sabe | se llama a `ask` | devuelve `No lo sé.` y `fuentes` vacía |
| CA-06 | RF-04 | un índice vacío | se llama a `ask` | devuelve `No lo sé.` y `fuentes` vacía sin llamar al LLM |
| CA-07 | RF-05 | chunks de varios archivos, con y sin página y alguno repetido | el LLM responde | `fuentes` tiene rutas relativas, página cuando existe, sin duplicados y en orden de similitud |
| CA-08 | RF-07 | una conversación sin historial | se pregunta | el LLM se llama una sola vez |
| CA-09 | RF-06, RF-07 | una conversación con un turno previo | se repregunta | se busca con la pregunta reformulada a partir del historial |
| CA-10 | RF-06 | 6 turnos previos | se repregunta | el primer turno no se envía |
| CA-11 | RF-08 | una conversación con historial | se reinicia, o se usa otra conversación | no se envía el historial anterior |
| CA-12 | RF-01 | OpenAI falla | se llama a `ask` | la excepción se propaga y el historial no cambia |
| CA-13 | RF-01, RF-05 | documentos indexados y la API real | se hace una pregunta cuya respuesta está en ellos | la respuesta contiene el dato y `fuentes` incluye su archivo |
| CA-14 | RF-04 | documentos indexados y la API real | se pregunta algo que no está en ellos | devuelve `No lo sé.` y `fuentes` vacía |

## 11. Supuestos
- El motor responde en el idioma de la pregunta; la frase `No lo sé.` es siempre en español.
- Para generar la respuesta se envía la pregunta reformulada, sin el historial.
- Las rutas de las fuentes usan `/`.
- Si se mueve la carpeta del proyecto, los chunks ya indexados muestran solo el nombre del archivo (dos homónimos se ven como una sola fuente) hasta que se rehaga `chroma_db/`.
- Las fuentes son los archivos de los chunks entregados al LLM, aunque el modelo haya usado solo algunos.
- Una misma conversación no se usa desde dos hilos a la vez.
- El historial guarda la pregunta original y la respuesta, incluidos los `No lo sé.`.
- Quien usa el motor le entrega el índice ya sincronizado.
- CA-13 y CA-14 se marcan como `integration` y gastan crédito mínimo.

## 12. Preguntas abiertas
Ninguna.
