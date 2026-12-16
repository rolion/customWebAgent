# Casos de prueba: Chunking y embeddings

- **Especificación:** specs/03-chunking-embeddings/spec.md
- **Arquitectura:** specs/03-chunking-embeddings/architecture.md

Convenciones de las pruebas unitarias:

- Usan `MockEmbedding(embed_dim=1536)` o un mock propio que registra cada llamada y los textos recibidos.
- "Tokens" se cuenta con `cl100k_base` sobre `chunk.get_content(MetadataMode.EMBED)`, sin fiarse del contador interno del divisor.
- Las frases de los datos están numeradas y no se repiten, para que el texto compartido entre chunks sea inequívoco.
- La configuración se prueba sin el `.env` de la persona desarrolladora: `load_dotenv` se sustituye o se redirige a un `.env` temporal.

"RNF" (sección 6) y "§n" indican casos que salen de otras secciones de la especificación, no de un criterio de aceptación.

## Matriz de casos de prueba

| ID | Criterio | Tipo | Escenario | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | unitaria | feliz | Un documento de unas 5 veces el tamaño (512/50), con `file_name` | Dividir y medir cada chunk | Varios `TextNode`; ninguno supera 512 tokens; en orden del texto y sin frases perdidas |
| CP-02 | CA-01 | unitaria | borde | Tamaños 64, 128, 512 y 1024; textos generados con semilla fija (tildes, "ñ", emojis, saltos de línea simples, dobles y triples, listas, filas tipo CSV); nombres de archivo cortos y largos | Dividir cada combinación y medir | Ningún texto a embeber supera el tamaño (cubre el exceso de hasta 2 tokens del separador) |
| CP-03 | CA-01 | unitaria | borde | Una sola "frase" sin puntuación y una sola "palabra" sin espacios, ambas de varias veces el tamaño | Dividir | Se cortan en varios chunks dentro del tamaño; no se pierde texto |
| CP-04 | CA-01 | unitaria | borde | Documento más corto que el tamaño | Dividir | Exactamente un chunk con el texto completo |
| CP-05 | CA-01 | unitaria | borde | Documentos con texto `""`, `"   "` y `"\n\n\n\t"`, mezclados con uno válido | Dividir | Solo hay chunks del válido; ningún chunk con texto vacío |
| CP-06 | CA-01 | unitaria | borde | Documento de unas 1000 veces el tamaño | Dividir y embeber con mock | Termina; todos dentro del tamaño, en orden y con embedding |
| CP-07 | CA-01 | unitaria | error | `CHUNK_SIZE=20`, overlap 0 y un `file_name` de más de 20 tokens | Dividir | Se lanza un error visible; no se devuelve ningún chunk |
| CP-08 | CA-01 | unitaria | borde | Documento con texto y metadatos; copia de su texto, metadatos y claves excluidas antes de dividir | Dividir dos veces el mismo documento | El documento queda idéntico (§7); ambas divisiones dan los mismos textos en el mismo orden, sin acumular resultados |
| CP-09 | CA-02 | unitaria | feliz | Texto corrido de frases de unos 10 tokens, sin párrafos; 128/50 | Dividir y comparar cada par consecutivo | El final del primero es el inicio del segundo; no vacío, de frases completas y de 50 tokens como máximo |
| CP-10 | CA-02 | unitaria | borde | Frases más largas que el overlap (80 palabras), 512/50 | Dividir | Sin error; los chunks pueden no compartir texto; si comparten, no más de 50 tokens (§9) |
| CP-11 | CA-02 | unitaria | borde | Frases cortas en párrafos separados por `\n\n\n`, cada párrafo mayor que el overlap y menor que el tamaño | Dividir y comparar | Sin error; los chunks pueden no compartir texto; si comparten, no más de 50 tokens (§9) |
| CP-12 | CA-02 | unitaria | borde | `CHUNK_SIZE`/overlap 128/122 y 512/506 (límite válido); 128/123 y 512/511 (inválidos) | Cargar la configuración y dividir | Los válidos dividen sin error; los inválidos dan `ConfigError` que nombra ambas variables |
| CP-13 | CA-02 | unitaria | borde | Dos documentos (dos páginas de un PDF, mismo `file_name`) con frases distintas | Dividir | Ningún chunk contiene texto de ambos; no hay overlap entre el último del primero y el primero del segundo (§7) |
| CP-14 | CA-03 | unitaria | feliz | `CHUNK_OVERLAP=0`, texto de frases numeradas | Dividir | Cada frase aparece en un solo chunk y ninguna falta |
| CP-15 | CA-04 | unitaria | feliz | `a.txt` y `b.csv` con textos distintos y varios chunks cada uno | Dividir | Cada chunk tiene el `file_name` y el `ref_doc_id` de su documento; salen en el orden de los documentos |
| CP-16 | CA-04 | unitaria | borde | `uno/nota.txt` y `dos/nota.txt` (mismo `file_name`, distinta `file_path`) y un PDF de 3 páginas con `page_label` | Dividir | Cada chunk conserva todos los metadatos de su origen (`file_path`, `page_label`) y su `ref_doc_id` |
| CP-17 | CA-05 | unitaria | feliz | 250 chunks de textos distintos; mock cuyo vector depende del texto | Generar embeddings | Cada chunk tiene 1536 valores, el vector de su propio texto, en el mismo orden |
| CP-18 | CA-05 | unitaria | borde | 250 chunks; mock que registra las llamadas por lote | Generar embeddings | Los textos se envían en lotes, no uno por llamada (RNF) |
| CP-19 | CA-05 | unitaria | borde | Chunks ya embebidos | Generar embeddings otra vez | Mismos chunks, sin duplicados, con 1536 valores; el texto enviado es igual que la primera vez (sin el vector anterior) |
| CP-20 | CA-05 | unitaria | error | 250 chunks; mock que lanza un error de red o cuota en el segundo lote | Generar embeddings | El error se propaga; no se devuelve resultado y ningún chunk queda con `embedding` (§9) |
| CP-21 | CA-05 | unitaria | seguridad | Clave ficticia y frase secreta en los chunks; fallos de CP-20 y CP-22; `caplog` y salida capturadas | Generar embeddings | Ni la clave ni el texto aparecen en logs ni en mensajes de error propios (RNF) |
| CP-22 | CA-06 | unitaria | error | Modelos que devuelven 8, 1535, 1537 y 3072 valores | Generar embeddings | Error en todos los casos; ningún chunk queda con `embedding` |
| CP-23 | CA-06 | unitaria | borde | Solo el último vector de varios lotes mide distinto de 1536 | Generar embeddings | Error; ningún chunk queda con `embedding`, tampoco los anteriores |
| CP-24 | CA-07 | unitaria | feliz | `OPENAI_API_KEY` ficticia, red bloqueada | `create_embed_model()` | `OpenAIEmbedding` con modelo `text-embedding-3-small`; sin llamadas de red |
| CP-25 | CA-07 | unitaria | error | `OPENAI_API_KEY` ausente, vacía o en blanco; chunks no vacíos | `embed_chunks(chunks)` sin modelo | `ConfigError` que nombra `OPENAI_API_KEY` |
| CP-26 | CA-07 | integración | feliz | API key real; marcador `integration`; dos textos cortos | Dividir y embeber con el modelo por defecto | Dos vectores de 1536 valores; la prueba queda excluida de `pytest` por defecto |
| CP-27 | CA-08 | unitaria | feliz | Documento con `file_path` (`C:\Users\persona\data\nota.txt`), `page_label="7"`, `file_name`; mock que registra textos | Dividir y embeber | El texto recibido contiene `nota.txt` y el texto del chunk; no la ruta ni `page_label` ni sus claves. Los metadatos siguen en el chunk |
| CP-28 | CA-08 | integración | seguridad | Archivos de `data/` cargados con `load_documents()` (PDF, TXT, DOCX, CSV); mock que registra textos | Cargar, dividir y embeber | Ningún texto contiene la ruta local ni metadatos distintos de `file_name`, tampoco `file_type`, `file_size` ni fechas |
| CP-29 | CA-08 | unitaria | seguridad | Chunks de CP-27 | Obtener `get_content(MetadataMode.LLM)` | Solo `file_name` y texto (§11) |
| CP-30 | CA-09 | unitaria | feliz | `CHUNK_SIZE=128` y `CHUNK_OVERLAP=20` en el entorno | Dividir sin pasar `config` | Ningún chunk supera 128 tokens y el texto compartido no supera 20 |
| CP-31 | CA-09 | unitaria | feliz | Las mismas variables solo en un `.env` temporal | Cargar la configuración y dividir | Se usan 128 y 20 |
| CP-32 | CA-09 | unitaria | borde | Valores distintos en el entorno y en `.env`; después, variable vacía en el entorno con valor en `.env` | Cargar la configuración | Gana el entorno; la vacía toma el valor por defecto |
| CP-33 | CA-10 | unitaria | feliz | Variables ausentes y sin `.env` | `load_chunking_config()` | 512 y 50 |
| CP-34 | CA-10 | unitaria | borde | Variables vacías en el entorno; después, vacías en `.env`; y solo una definida | `load_chunking_config()` | La vacía toma su valor por defecto; la definida se respeta |
| CP-35 | CA-10 | unitaria | borde | Valor solo con espacios (`"   "`) | `load_chunking_config()` | Se usa el valor por defecto |
| CP-36 | CA-11 | unitaria | error | `CHUNK_SIZE` = `abc`, `12.5`, `0`, `-1` | `load_chunking_config()` | `ConfigError` que nombra `CHUNK_SIZE` |
| CP-37 | CA-11 | unitaria | error | `CHUNK_OVERLAP` = `abc`, `1.5`, `-1` | `load_chunking_config()` | `ConfigError` que nombra `CHUNK_OVERLAP` |
| CP-38 | CA-11 | unitaria | borde | Tamaño/overlap: 100/100, 100/95 (inválidos); 100/94, 100/0 (válidos) | `load_chunking_config()` | Los inválidos dan `ConfigError` que nombra ambas variables; los válidos se cargan |
| CP-39 | CA-11 | unitaria | borde | `CHUNK_SIZE=40` y `CHUNK_OVERLAP` sin definir (por defecto 50) | `load_chunking_config()` | `ConfigError` que nombra `CHUNK_OVERLAP` y `CHUNK_SIZE` |
| CP-40 | CA-12 | unitaria | feliz | Sin `OPENAI_API_KEY`, sin `.env` y con sockets bloqueados | Ejecutar `pytest` | Toda la suite por defecto pasa, incluidas las pruebas anteriores, sin intentos de red |
| CP-41 | CA-12 | unitaria | borde | Las mismas condiciones, proceso nuevo | Importar, cargar configuración y dividir | Funciona sin clave ni red (RNF) |
| CP-42 | CA-13 | unitaria | feliz | `[]` y mock que cuenta llamadas | Dividir y embeber | `[]` en ambos pasos; el modelo no se llama |
| CP-43 | CA-13 | unitaria | borde | `[]` sin modelo inyectado y sin `OPENAI_API_KEY` | `embed_chunks([])` | `[]`, sin `ConfigError` y sin crear el modelo |
| CP-44 | CA-13 | unitaria | borde | Solo documentos vacíos o en blanco | Dividir y embeber | `[]`; el modelo no se llama |
| CP-45 | §3 | integración | feliz | Venv nuevo | Instalar `requirements.txt`, revisar `.env.example` y README, ejecutar `pytest` | Instala sin conflictos; `llama-index-embeddings-openai==0.8.0` fijado; `CHUNK_SIZE` y `CHUNK_OVERLAP` documentados; copiar `.env.example` sin cambiarlos da 512 y 50 |

No hay casos visuales ni e2e (no hay interfaz) ni de concurrencia (las funciones no comparten estado ni persisten). No hay prueba de rendimiento porque la especificación no lo pide; CP-06 solo comprueba que un documento grande termina bien. Los reintentos ante fallos de la API son de la librería y no se prueban.

## Riesgos detectados

Comprobados con las versiones fijadas y resueltos en la spec y la arquitectura:

- **CP-05:** un documento vacío produce un chunk vacío; hay que descartarlo.
- **CP-11:** con párrafos separados por `\n\n\n` no hay overlap; se admite.
- **CP-12:** el margen del tamaño obliga a exigir overlap ≤ tamaño − 6.

Pendiente de cuidar al escribir las pruebas:

- **CP-31 a CP-34:** `load_dotenv()` busca `.env` subiendo desde `src/webagent/`, así que un `.env` real puede alterar las pruebas si no se aísla.

## Preguntas abiertas

Ninguna.
