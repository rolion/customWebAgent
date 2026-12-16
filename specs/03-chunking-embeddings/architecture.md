# Arquitectura: Chunking y embeddings

- **Especificación:** specs/03-chunking-embeddings/spec.md
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `src/webagent/documents.py`: `load_documents()` devuelve `list[Document]`; un PDF produce uno por página.
- `src/webagent/config.py`: `load_config()` exige `OPENAI_API_KEY`; no hay más configuración.
- `app.py` solo valida la configuración. Pruebas en `tests/`, con integración excluida por defecto.

Comprobado ejecutando las versiones fijadas (`llama-index-core` 0.14.26, `llama-index-embeddings-openai` 0.8.0):
- `SentenceSplitter` solapa **frases enteras**: con frases cortas y overlap 50 compartió 34-46 tokens; con frases de 80 palabras, 0.
- Descuenta del tamaño los metadatos visibles, pero no el separador entre metadatos y texto: el texto a embeber puede **superar `chunk_size` en hasta 2 tokens** (400 entradas aleatorias).
- Divide sin acceso a la red (tokenizador y datos incluidos en el paquete).
- Un documento vacío produce un chunk vacío.
- Los párrafos separados por `\n\n\n` se solapan como unidad: si superan el overlap, no comparten texto. Con `\n\n` sí hay overlap.
- Si los metadatos ocupan casi todo el tamaño, avisa por consola; si no caben, lanza `ValueError`.
- `file_path` (ruta local completa) se envía por defecto al embedding y al LLM; `file_name` no.
- `OpenAIEmbedding` agrupa en lotes de 100 y reintenta.

## 2. Arquitectura propuesta
```mermaid
flowchart LR
    A[load_documents] --> B[split_documents] --> C[embed_chunks] --> D[(Chroma, tarjeta 4)]
    E[load_chunking_config] --> B
    F[OpenAIEmbedding o mock] --> C
```

```python
# config.py
load_chunking_config() -> ChunkingConfig(chunk_size, chunk_overlap)   # no exige API key

# chunking.py
split_documents(documents, config: ChunkingConfig | None = None) -> list[TextNode]

# embeddings.py
create_embed_model() -> BaseEmbedding          # text-embedding-3-small; usa load_config()
embed_chunks(chunks, embed_model: BaseEmbedding | None = None) -> list[TextNode]
```

- `split_documents` trabaja sobre **copias** de los documentos en las que se excluyen, para el embedding y el LLM, todos los metadatos salvo `file_name`. Los nodos heredan esa exclusión.
- Pasa a `SentenceSplitter` el tamaño menos un margen fijo (constante con nombre) que cubre el separador, y un tokenizador que cuenta el texto también con los saltos de línea reemplazados por espacios, que es como lo envía `OpenAIEmbedding`. Si aun así algún chunk se pasa, vuelve a dividir ese documento con un tamaño menor, para que RF-01 se cumpla. El margen es de 5 tokens y la configuración exige `CHUNK_OVERLAP` ≤ `CHUNK_SIZE` − 6, para que el divisor nunca reciba un overlap mayor o igual que su tamaño.
- Descarta los chunks vacíos: un documento vacío produce uno.
- `embed_chunks` pide los vectores con `get_text_embedding_batch` sobre `get_content(MetadataMode.EMBED)`, comprueba que midan 1536 y solo entonces los asigna: un fallo no deja chunks a medias.
- Con lista vacía no crea el modelo, así que no exige API key.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `src/webagent/config.py` | Añadir `ChunkingConfig` y `load_chunking_config()`; `load_config()` no cambia | RF-06, RF-07 |
| `src/webagent/chunking.py` | Nuevo | RF-01 a RF-03, RF-05 |
| `src/webagent/embeddings.py` | Nuevo | RF-04, RF-08 |
| `tests/test_chunking.py`, `tests/test_embeddings.py` | Nuevos, con `MockEmbedding` | Todos |
| `tests/test_config.py` | Casos de chunking | RF-06, RF-07 |
| `tests/test_smoke_api.py` o nuevo | Prueba `integration` de embeddings reales | RF-04 |
| `requirements.txt` | Fijar `llama-index-embeddings-openai==0.8.0` | RF-04 |
| `.env.example`, `README.md` | Documentar `CHUNK_SIZE` y `CHUNK_OVERLAP` | RF-06 |

## 4. Datos e integraciones
Sin persistencia. Solo `embed_chunks` con el modelo real envía datos a OpenAI: nombre de archivo y texto de cada chunk.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| `SentenceSplitter` con overlap como máximo | Ventana exacta de tokens | Decisión del usuario: no cortar frases. |
| Dos funciones (dividir y embeber) | `IngestionPipeline` de LlamaIndex | Permite dividir sin API key y validar la dimensión; no hace falta caché. |
| Modelo inyectable como parámetro | `Settings.embed_model` global | Pruebas sin estado global. |
| Modelo fijo en código | Variable de entorno | Cambiarlo cambiaría la dimensión del índice. |
| Configuración de chunking separada de `Config` | Añadir campos a `Config` | Dividir no debe exigir API key. |

## 6. Riesgos
- El margen se midió empíricamente; la prueba de CA-01 debe medir los tokens reales con varios tamaños.
- Un nombre de archivo muy largo con un `CHUNK_SIZE` muy pequeño produce `ValueError`.
- La tarjeta 4 debe reutilizar el mismo modelo para las consultas.
- Cada ejecución recalcula (y paga) los embeddings hasta que la tarjeta 4 los guarde.

## 7. Plan de implementación
1. Configuración de chunking y sus pruebas. *(CA-09 a CA-11)*
2. Pruebas y código de `chunking.py`. *(CA-01 a CA-04)*
3. Pruebas y código de `embeddings.py`. *(CA-05 a CA-08, CA-13)*
4. Prueba de integración, dependencia, `.env.example` y README. *(CA-12)*
