# Especificación: Índice vectorial persistente en Chroma

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/LveIjyVS (tarjeta "[Fase 4] 4. Índice vectorial persistente en Chroma", tablero "My Web Agent")

## 1. Descripción
Fase 4 de "My Web Agent" (agente RAG sobre documentos propios). Los chunks de la tarjeta 3 y sus embeddings se guardan en una base Chroma local y persistente, para no volver a calcular (ni pagar) embeddings en cada arranque. Bloquea las tarjetas 5 y 7.

## 2. Resultado esperado
Al ejecutar `python app.py`, el índice en disco queda igual que el contenido de `data/`: solo se piden a OpenAI los embeddings de lo nuevo o modificado, se borra lo que ya no existe y se muestra un resumen. Si nada cambió, no se llama a la API de embeddings. El código de la fase siguiente obtiene un índice de LlamaIndex listo para consultar.

## 3. Alcance
**Incluye:**
- Índice Chroma persistente en una carpeta local no versionada.
- Sincronización del índice con `data/`: añadir, reutilizar y borrar.
- Indexado al arrancar `app.py`, con resumen y errores claros.
- Recuperación por similitud a través del índice de LlamaIndex.
- Pruebas sin costo, incluida una respuesta real grabada para la búsqueda.
- Actualización de `requirements.txt`, `.gitignore` y README.

**No incluye:**
- Motor de preguntas, respuestas del LLM e interfaz (tarjetas posteriores).
- Re-indexar mientras la app está en marcha o vigilar la carpeta.
- Configurar por entorno la ubicación del índice o el nombre de la colección.
- Cambios en la carga, el chunking o el modelo de embeddings.
- Varios procesos escribiendo el índice a la vez.

## 4. Usuarios y casos de uso
- **Persona usuaria del agente:** pone sus documentos en `data/`, arranca la app y ve qué se indexó.
- **Persona desarrolladora (tarjeta 5):** recibe un `VectorStoreIndex` y recupera los chunks más parecidos a una pregunta.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | Guardar en una base Chroma persistente, en `chroma_db/` en la raíz del proyecto, un vector por chunk con su texto y metadatos. | Alta |
| RF-02 | Al sincronizar, pedir embeddings solo de los chunks que no están en el índice; los demás se reutilizan desde disco. | Alta |
| RF-03 | Sincronizar no duplica vectores: cada chunk tiene un identificador estable entre ejecuciones. | Alta |
| RF-04 | Borrar del índice los vectores de chunks que ya no existen (archivo borrado o modificado, o cambio de `CHUNK_SIZE`/`CHUNK_OVERLAP`). | Alta |
| RF-05 | Entregar un `VectorStoreIndex` de LlamaIndex sobre la colección, que use `text-embedding-3-small` para las consultas y devuelva los chunks más similares. | Alta |
| RF-06 | `app.py` sincroniza al arrancar y muestra cuántos chunks se añadieron, reutilizaron y borraron. | Alta |
| RF-07 | Si el indexado falla, `app.py` termina con código distinto de cero y un mensaje claro, y el índice anterior no pierde vectores. | Alta |

## 6. Requisitos no funcionales
- Sin cambios en `data/`, arrancar no hace llamadas a la API de embeddings.
- Chroma no envía telemetría ni descarga modelos.
- El índice contiene texto de los documentos: queda solo en disco local y git lo ignora.
- La API key y el contenido de los documentos no se escriben en logs ni mensajes de error propios.
- Las pruebas no escriben en el `chroma_db/` real ni gastan crédito.
- Dependencias nuevas fijadas con `==`.

## 7. Datos, entradas y salidas
- **Entrada:** documentos de `data/` (vía `load_documents` y `split_documents`).
- **Persistencia:** colección Chroma con identificador, vector (1536), texto y metadatos por chunk.
- **Salida:** un `VectorStoreIndex` y el recuento de añadidos, reutilizados y borrados.
- **Identidad de un chunk:** modelo de embeddings, ruta relativa dentro de `data/`, página y texto enviado al embedding. Fechas, tamaño del archivo y ubicación del proyecto no cuentan.

## 8. Integraciones y dependencias
- Depende de la tarjeta 3 (terminada).
- `chromadb==1.5.9` (ya fijada) y `llama-index-vector-stores-chroma==0.7.0` (nueva).
- API de embeddings de OpenAI: para chunks nuevos y para el texto de cada consulta.

## 9. Errores y casos límite
| Caso | Comportamiento |
|------|----------------|
| Primer arranque, sin `chroma_db/` | Se crea y se indexa todo |
| `data/` sin cambios | Nada se añade ni se borra; no se llama a la API |
| Archivo modificado | Se embeben sus chunks nuevos y se borran los que ya no existen |
| Archivo renombrado o movido dentro de `data/` | Se borran los anteriores y se vuelven a embeber |
| Archivo con otra fecha pero igual contenido | Se reutiliza |
| Dos archivos con el mismo contenido, o texto repetido en uno | Un vector por chunk; no se fusionan |
| Carpeta `data/` vacía o inexistente | El índice queda sin vectores y las consultas devuelven una lista vacía; `app.py` avisa y termina con código 0; no se llama a la API |
| Archivo que ya estaba indexado y ahora no se puede leer | Se avisa (tarjeta 2) y sus vectores se borran; al volver a leerse se embeben de nuevo |
| La API falla al embeber | No se añade ni borra nada; `app.py` sale con error |
| Interrupción a mitad de la escritura | La siguiente sincronización completa lo que falte, sin duplicar |
| Índice dañado o ilegible (detectado por Chroma) | Error que indica la carpeta; no se borra automáticamente. El daño parcial que Chroma no detecta queda fuera de alcance |
| Cualquier otro fallo de indexado (p. ej. de disco) | Mensaje con el tipo de error y salida distinta de cero |
| Configuración inválida o falta la API key | `ConfigError` existente, mensaje y salida distinta de cero |

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | un índice vacío y documentos en una carpeta | se sincroniza | el número de vectores en Chroma es igual al número de chunks |
| CA-02 | RF-01, RF-02 | un índice ya sincronizado | un proceso nuevo vuelve a sincronizar sin cambios | carga desde disco y no se llama al modelo de embeddings |
| CA-03 | RF-03 | un archivo ya indexado | se indexa otra vez | la cantidad e identificadores de vectores no cambian |
| CA-04 | RF-02 | un índice sincronizado | se añade un archivo | solo se embeben los chunks del archivo nuevo |
| CA-05 | RF-04 | un índice sincronizado | se borra un archivo | sus vectores desaparecen y no se llama al modelo |
| CA-06 | RF-04 | un índice sincronizado | se modifica un archivo | no queda texto antiguo y el total es igual al de chunks actuales |
| CA-07 | RF-05 | documentos indexados con embeddings reales | se busca una frase literal de uno de ellos | el chunk que la contiene está entre los 3 primeros |
| CA-08 | RF-05 | un índice cargado desde disco | se consulta | devuelve chunks con texto y `file_name`, usando el mismo modelo que el indexado |
| CA-09 | RF-06 | documentos en `data/` | se ejecuta `python app.py` | termina con código 0 y muestra añadidos, reutilizados y borrados |
| CA-10 | RF-07 | un índice sincronizado y un modelo que falla | se añade un archivo y se sincroniza | se informa el error y los vectores anteriores siguen intactos |
| CA-11 | RF-07 | falta la API key o el indexado falla | se ejecuta `app.py` | mensaje claro, sin la API key, y código distinto de cero |

## 11. Supuestos
- `chroma_db/` es una ubicación fija; el código permite indicar otra (para pruebas).
- La similitud se mide por coseno.
- Los metadatos guardados (incluida la ruta local) no salen del equipo; si el proyecto se mueve de carpeta, la ruta guardada queda desactualizada hasta que el chunk cambie.
- Los archivos que `load_documents` omite no están en el índice.
- Para rehacer el índice desde cero basta borrar `chroma_db/`.
- CA-07 se automatiza con una respuesta real grabada; grabarla una vez requiere API key y gasta crédito mínimo.

## 12. Preguntas abiertas
Ninguna.
