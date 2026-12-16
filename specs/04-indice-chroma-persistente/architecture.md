# Arquitectura: Índice vectorial persistente en Chroma

- **Especificación:** specs/04-indice-chroma-persistente/spec.md
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `load_documents(data_dir)` → `split_documents()` → `embed_chunks()`; todo en memoria.
- `create_embed_model()` crea `text-embedding-3-small` y exige API key.
- `app.py` solo valida la configuración. `chromadb==1.5.9` está en `requirements.txt` sin usar.
- La suite actual pasa (141 pruebas, 3 de integración excluidas) en Python 3.12.

Comprobado ejecutando `chromadb` 1.5.9 y `llama-index-vector-stores-chroma` 0.7.0, con la red bloqueada:
- El `node_id` de un chunk es **distinto en cada ejecución**: hay que asignar uno estable.
- `add` con un identificador que ya existe no duplica (ni actualiza).
- Guarda texto, metadatos y `excluded_embed_metadata_keys`; el chunk recuperado conserva `file_name` y la ruta sigue excluida.
- `ChromaVectorStore.add` parte las escrituras en lotes; el máximo por operación es 5461.
- `VectorStoreIndex.from_vector_store(store, embed_model=...)` consulta lo ya guardado.
- Con `anonymized_telemetry=False` y `embedding_function=None` no hubo intentos de red.

## 2. Arquitectura propuesta
```mermaid
flowchart LR
    D[data/] --> L[load_documents] --> S[split_documents] --> I[sync_index]
    I -->|IDs estables: ¿qué falta?| C[(chroma_db/)]
    I -->|solo los nuevos| E[embed_chunks] --> C
    C --> V[VectorStoreIndex] --> Q[tarjeta 5]
    A[app.py] --> I
```

```python
# index.py
DEFAULT_INDEX_DIR = <raíz>/chroma_db

@dataclass(frozen=True)
class SyncResult:
    index: VectorStoreIndex
    added: int
    reused: int
    removed: int

sync_index(data_dir=DEFAULT_DATA_DIR, index_dir=DEFAULT_INDEX_DIR,
           embed_model: BaseEmbedding | None = None,
           chunking: ChunkingConfig | None = None) -> SyncResult
```

Pasos de `sync_index`:
1. Cargar y dividir (local, sin API).
2. Asignar a cada chunk `id = sha256(modelo, ruta relativa, page_label, texto EMBED, nº de repetición)`.
3. Abrir `PersistentClient` y la colección (coseno, sin función de embedding propia, sin telemetría).
4. Comparar con los IDs guardados: nuevos, reutilizados, sobrantes.
5. `embed_chunks(nuevos)`; si falla, no se ha escrito nada.
6. Añadir los nuevos y **después** borrar los sobrantes (en lotes).
7. Devolver el `VectorStoreIndex` con el modelo explícito. Sin indicarlo, LlamaIndex usaría su modelo global por defecto, distinto del usado al indexar.

`app.py`: valida la configuración, llama a `sync_index()`, imprime el resumen y convierte cualquier fallo en un mensaje y salida 1: `ConfigError` muestra su texto; el resto, el tipo de error y la carpeta del índice, no el texto original. Sin documentos, avisa y termina con código 0.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `src/webagent/index.py` | Nuevo: IDs, sincronización e índice | RF-01 a RF-05 |
| `app.py` | Sincronizar, resumen y errores | RF-06, RF-07 |
| `tests/test_index.py` | Nuevo, con Chroma en carpeta temporal y un modelo falso determinista que cuenta llamadas | RF-01 a RF-05 |
| `tests/test_app.py` | Sustituir `sync_index`; las pruebas actuales indexarían de verdad | RF-06, RF-07 |
| `tests/test_index_recorded.py` y cassette | Búsqueda con respuesta real grabada | RF-05 |
| `requirements.txt` | `llama-index-vector-stores-chroma==0.7.0` | RF-01 |
| `.gitignore` | `chroma_db/` | RF-01 |
| `README.md` | Indexado al arrancar, gasto, dónde vive el índice y cómo rehacerlo | RF-06 |

Puede romperse: `python app.py` deja de ser una simple verificación del entorno: indexa y **gasta crédito** la primera vez (hay que actualizar el README).

## 4. Datos e integraciones
`chroma_db/`: una colección `documentos`. A OpenAI van el nombre y el texto de los chunks nuevos, y el texto de las consultas.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| Reflejar `data/` | Solo añadir; reconstruir a mano | Decisión del usuario. |
| Indexar al arrancar `app.py` | Solo funciones | Decisión del usuario. |
| `llama-index-vector-stores-chroma` | `chromadb` directo | Decisión del usuario: la tarjeta 5 usa el índice tal cual. |
| IDs derivados del contenido | Manifiesto de archivos; `IngestionPipeline` con docstore | No hay un segundo estado que desincronizar y cubre cambios de chunking. |
| Ruta relativa en el ID | `chunk.hash` | `chunk.hash` incluye fechas y ruta absoluta: tocar o mover el proyecto obligaría a re-pagar. |
| Añadir antes de borrar | Borrar antes | Un fallo nunca deja el índice con menos contenido. |

## 6. Riesgos
- Un archivo bloqueado o dañado temporalmente pierde sus vectores y se vuelve a pagar.
- Si la API falla a mitad de muchos lotes, lo ya embebido en esa ejecución se pierde y se paga otra vez.
- Cambiar la forma de calcular el ID re-indexa todo.
- Chroma puede mantener archivos abiertos en Windows; las pruebas de "reinicio" deben usar un proceso nuevo.
- Grabar el cassette de CA-07 necesita API key.

## 7. Plan de implementación
1. Dependencia y `.gitignore`.
2. IDs estables y primera indexación, con pruebas. *(CA-01, CA-03)*
3. Reutilizar, añadir, borrar y fallos. *(CA-02, CA-04 a CA-06, CA-10)*
4. Índice de consulta y cassette. *(CA-07, CA-08)*
5. `app.py`, sus pruebas y README. *(CA-09, CA-11)*
