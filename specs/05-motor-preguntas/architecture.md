# Arquitectura: Motor de preguntas con gpt-4o-mini

- **Especificación:** specs/05-motor-preguntas/spec.md
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `src/webagent/index.py`: `sync_index()` devuelve un `VectorStoreIndex` sobre Chroma con `text-embedding-3-small`.
- `src/webagent/chunking.py`: al LLM solo le llega el metadato `file_name`; `file_path` (absoluta) y `page_label` quedan en los metadatos del chunk.
- `src/webagent/config.py`: `load_config()`, `load_chunking_config()` y `ConfigError`.
- `app.py`: solo indexa; no hay LLM ni interfaz.

## 2. Arquitectura propuesta
Un módulo nuevo, `engine.py`, con una clase por conversación:

```python
conversation = Conversation(sync_index().index)   # opcionales: llm, top_k, data_dir
conversation.ask("¿Cuánto cuesta?")                      # {"respuesta": ..., "fuentes": [...]}
conversation.reset()
```

```mermaid
flowchart LR
    Q[pregunta] --> H{¿historial?}
    H -- sí --> R[gpt-4o-mini: reformular]
    H -- no --> S[retriever top_k]
    R --> S
    S -- sin chunks --> N[No lo sé, sin fuentes]
    S --> A[gpt-4o-mini: responder con el contexto]
    A -- dice que no lo sabe --> N
    A -- responde --> F[respuesta + fuentes]
```

- La conversación recibe el índice; no lo sincroniza. La UI llamará a `sync_index()` una vez y creará una conversación por usuario.
- `llm` es inyectable (`llama_index.core.llms.LLM`); por defecto `OpenAI(model="gpt-4o-mini", temperature=0)` con la key de `load_config()`.
- El contexto se arma con `file_name` y el texto de cada chunk, sin ningún otro metadato.
- La respuesta se pide con la pregunta reformulada, sin historial.
- La ruta de la fuente se calcula respecto a `data_dir` (por defecto `DEFAULT_DATA_DIR`), con `/`; si queda fuera, se usa `file_name`.
- El historial se actualiza solo cuando la respuesta se obtuvo completa.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `src/webagent/engine.py` (nuevo) | `Conversation`, prompts, detección de "No lo sé" y formato de fuentes | RF-01, RF-03 a RF-08 |
| `src/webagent/config.py` | `load_query_config()` para `TOP_K`, con `_read_int` | RF-02 |
| `requirements.txt` | Fijar `llama-index-llms-openai` | RF-01 |
| `.env.example`, `README.md` | `TOP_K` y uso del motor | RF-02 |
| `tests/test_engine.py` (nuevo) | Pruebas con LLM y embeddings falsos | CA-01 a CA-12 |
| `tests/test_engine_integration.py` (nuevo) | Preguntas reales sobre `data/` de ejemplo, en un índice temporal | CA-13, CA-14 |
| `tests/test_config.py` | `TOP_K` válido e inválido | CA-02, CA-03 |

Nada existente cambia de comportamiento.

## 4. Datos e integraciones
OpenAI recibe: el historial reciente y la repregunta (reformulación), la pregunta para el embedding, y la pregunta con los chunks (respuesta). No se persiste nada nuevo.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| Lógica propia sobre `index.as_retriever()` y `llm.chat()` | `CondensePlusContextChatEngine` o `as_query_engine` de LlamaIndex | Control directo de los prompts, del recorte a 5 turnos, de las fuentes, del índice vacío y de no alterar el historial ante fallos; se prueba con un LLM falso |
| Detectar "No lo sé" por el inicio del texto normalizado | Salida estructurada (JSON con `respondible`) | Más simple y con una sola llamada |
| El prompt decide si hay respuesta | Umbral de similitud | Un umbral fijo descarta preguntas válidas y habría que calibrarlo |
| Inyectar el índice | Que el motor llame a `sync_index()` | Evita releer documentos en cada conversación |

El historial en el motor, la reformulación y los 5 turnos los eligió el usuario.

## 6. Riesgos
- El modelo puede responder con conocimiento propio pese al prompt; CA-14 lo comprueba con un caso, no lo garantiza.
- Una respuesta parcial que empiece por "No lo sé" se convierte en `No lo sé.`.
- La reformulación puede cambiar el sentido de la pregunta.
- Un documento puede contener instrucciones que el modelo obedezca (mitigado con delimitadores).
- Supuesto a comprobar al instalar: la versión de `llama-index-llms-openai` que arrastra `llama-index==0.14.26`.

## 7. Plan de implementación
1. `TOP_K` en configuración (CA-02, CA-03).
2. Respuesta sin historial: recuperación, prompt, "No lo sé" e índice vacío (CA-01, CA-04 a CA-06, CA-08, CA-12).
3. Fuentes (CA-07).
4. Historial, reformulación y reinicio (CA-09 a CA-11).
5. Pruebas de integración (CA-13, CA-14), dependencia, `.env.example` y README.
