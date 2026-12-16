# Especificación: Chunking y embeddings

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/xI4FwBNU/3-fase-3-3-chunking-y-embeddings (tarjeta "[Fase 3] 3. Chunking y embeddings", tablero "My Web Agent")

## 1. Descripción
Fase 3 de "My Web Agent" (agente RAG sobre documentos propios). Los documentos que devuelve `load_documents()` (tarjeta 2) se dividen en fragmentos ("chunks") con `SentenceSplitter` y cada fragmento recibe su embedding de OpenAI `text-embedding-3-small`. El resultado es la entrada del índice en Chroma (tarjeta 4, bloqueada por esta).

## 2. Resultado esperado
El código de la fase de indexado puede convertir una lista de documentos en una lista de chunks, cada uno con su texto, el nombre del archivo de origen y un embedding de 1536 dimensiones. El tamaño de chunk y el overlap se cambian en `.env`, sin tocar código.

## 3. Alcance
**Incluye:**
- División de documentos en chunks.
- Generación de embeddings para los chunks.
- Configuración de tamaño y overlap por variables de entorno.
- Pruebas unitarias con embedding mock, sin API key ni costo.
- Una prueba de integración opcional contra la API real.
- Una respuesta real grabada (sin key ni datos de la cuenta) que las pruebas reproducen sin costo.
- Actualización de `.env.example`, `requirements.txt` y README.

**No incluye:**
- Índice en Chroma, persistencia o caché de embeddings (tarjeta 4).
- Motor de preguntas e interfaz; cambios en `app.py`.
- Cambios en la carga de documentos.
- Elegir el modelo de embeddings por configuración.

## 4. Usuarios y casos de uso
- **Persona desarrolladora:** desde la fase de indexado, divide los documentos cargados y obtiene sus embeddings; ajusta tamaño y overlap en `.env`.
- No hay usuario final ni interfaz en esta tarea.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | Dividir cada documento en chunks con `SentenceSplitter`. El texto enviado al embedding (nombre de archivo y texto del chunk) no supera el tamaño configurado, medido en tokens. | Alta |
| RF-02 | Chunks consecutivos de un mismo documento comparten **hasta** el overlap configurado, en frases completas. | Alta |
| RF-03 | Cada chunk conserva los metadatos de su documento de origen, incluido `file_name`. | Alta |
| RF-04 | Generar para cada chunk un embedding con `text-embedding-3-small`, de 1536 dimensiones. Otra dimensión es un error. | Alta |
| RF-05 | El texto enviado al embedding contiene solo el nombre del archivo y el texto del chunk; nunca la ruta local ni otros metadatos. | Alta |
| RF-06 | Leer `CHUNK_SIZE` (512 por defecto) y `CHUNK_OVERLAP` (50 por defecto) del entorno o de `.env`. | Alta |
| RF-07 | Rechazar con un error claro, que nombre la variable, los valores inválidos. | Media |
| RF-08 | El modelo de embeddings se puede sustituir desde el código (mock en pruebas). | Alta |

## 6. Requisitos no funcionales
- Dividir documentos y cargar la configuración de chunking funciona sin `OPENAI_API_KEY` y sin red.
- Los tests unitarios no llaman a la API ni gastan crédito.
- Los textos se envían a la API en lotes, no uno por llamada.
- La API key y el contenido de los documentos no se escriben en logs ni en mensajes de error propios.
- Dependencias nuevas fijadas con `==`.

## 7. Datos, entradas y salidas
- **Entrada:** lista de `Document` de LlamaIndex y configuración de tamaño y overlap.
- **Salida:** lista de nodos de LlamaIndex (`TextNode`), en el orden de los documentos y del texto, cada uno con texto, metadatos, referencia al documento de origen y `embedding`.
- Los documentos de entrada no se modifican.
- Cada documento se divide por separado: no hay chunks ni overlap que crucen dos documentos (un PDF es un documento por página).
- Todo en memoria.

## 8. Integraciones y dependencias
- Depende de la tarjeta 2 (terminada).
- `llama-index` (`SentenceSplitter`, `MockEmbedding`), ya presente.
- `llama-index-embeddings-openai` (ya se instala con `llama-index`; se fija explícitamente).
- API de embeddings de OpenAI, solo al generar embeddings.

## 9. Errores y casos límite
| Caso | Comportamiento |
|------|----------------|
| Lista de documentos o de chunks vacía | Lista vacía, sin llamar a la API |
| Documento vacío o solo con espacios | No produce chunks |
| Documento más corto que el tamaño | Un solo chunk |
| Frases más largas que el overlap, o párrafos separados por 2 o más líneas en blanco | El overlap entre esos chunks puede ser 0 |
| Overlap cercano al tamaño (p. ej. 64/50) | Algunos chunks consecutivos pueden no compartir texto: las frases no caben juntas |
| Frase o palabra más larga que el tamaño | Se corta para respetar el tamaño |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` ausente o vacío | Valor por defecto |
| No es un entero; tamaño ≤ 0; overlap < 0 | `ConfigError` que nombra la variable |
| Overlap mayor que tamaño − 6 (incluye el overlap por defecto con un tamaño ≤ 55) | `ConfigError` que nombra `CHUNK_OVERLAP` y `CHUNK_SIZE` |
| Valor solo con espacios | Se trata como vacío |
| Variable definida en el entorno y en `.env` | Gana el entorno, aunque esté vacía |
| Tamaño demasiado pequeño para que quepa el nombre del archivo | Error visible; no se generan chunks que lo superen |
| Falta `OPENAI_API_KEY` al generar embeddings reales | `ConfigError` existente |
| La API falla (red, cuota, key inválida) | Tras los reintentos de la librería, el error se propaga; no se devuelven resultados parciales |
| Embedding con dimensión distinta de 1536 | Error |

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | un documento de varias veces el tamaño configurado | se divide | hay varios chunks y el texto enviado al embedding de cada uno no supera el tamaño en tokens |
| CA-02 | RF-02 | un documento de frases más cortas que el overlap, sin saltos de párrafo de 2 o más líneas en blanco, y un overlap holgado respecto al tamaño (p. ej. 128/50 o 512/50) | se divide | cada par de chunks consecutivos comparte un texto no vacío (final del primero = inicio del segundo) de como mucho `CHUNK_OVERLAP` tokens |
| CA-03 | RF-02 | `CHUNK_OVERLAP=0` | se divide | los chunks consecutivos no repiten texto |
| CA-04 | RF-03 | documentos de dos archivos distintos | se dividen | cada chunk tiene el `file_name` y la referencia del documento del que salió |
| CA-05 | RF-04 | chunks y un embedding mock de 1536 | se generan embeddings | cada chunk tiene un embedding de 1536 valores, en el mismo orden |
| CA-06 | RF-04 | un modelo que devuelve otra dimensión | se generan embeddings | se lanza un error |
| CA-07 | RF-04 | no se indica modelo | se crea el modelo por defecto | es `text-embedding-3-small` |
| CA-08 | RF-05 | un documento con `file_path`, `page_label` y `file_name` | se generan embeddings | el texto recibido por el modelo contiene `file_name` y el texto del chunk, y no la ruta ni los demás metadatos |
| CA-09 | RF-06 | `CHUNK_SIZE` y `CHUNK_OVERLAP` definidos en el entorno o `.env` | se divide | se usan esos valores |
| CA-10 | RF-06 | variables sin definir o vacías | se carga la configuración | tamaño 512 y overlap 50 |
| CA-11 | RF-07 | un valor inválido (texto, 0, negativo, overlap mayor que tamaño − 6) | se carga la configuración | `ConfigError` que nombra la variable |
| CA-12 | RF-08 | sin `OPENAI_API_KEY` y con la red bloqueada | se ejecutan las pruebas unitarias con mock | pasan |
| CA-13 | RF-01 | una lista vacía de documentos | se divide y se generan embeddings | resultado vacío y el modelo no se llama |

## 11. Supuestos
- El tamaño se mide en tokens del tokenizador de LlamaIndex (`cl100k_base`, el de `text-embedding-3-small`).
- El nombre del archivo cuenta dentro del tamaño configurado, así que el texto propio del chunk es algo menor.
- Los metadatos (incluida `file_path`) se conservan en el chunk; solo se excluyen de lo que se envía a OpenAI, tanto al embedding como al futuro LLM.
- No se garantiza un overlap mínimo; `CHUNK_OVERLAP` es el máximo.
- La prueba de integración real queda excluida por defecto, como la existente.

## 12. Preguntas abiertas
Ninguna.
