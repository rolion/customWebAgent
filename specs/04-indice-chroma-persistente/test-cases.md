# Casos de prueba: Índice vectorial persistente en Chroma

- **Especificación:** specs/04-indice-chroma-persistente/spec.md
- **Arquitectura:** specs/04-indice-chroma-persistente/architecture.md

Convenciones:

- "Modelo falso": `BaseEmbedding` determinista de 1536 dimensiones que registra cada llamada y los textos recibidos.
- Cada prueba usa su propia carpeta de datos y de índice temporales. Ninguna usa el `chroma_db/` ni el `data/` reales.
- Las pruebas de `sync_index` usan Chroma real en disco. Por eso son de integración local, sin red ni costo, y deben correr en la suite por defecto (sin la marca `integration`, que hoy queda excluida).
- "Proceso nuevo" es un `subprocess`, porque Chroma puede retener archivos abiertos en Windows.
- "Estado del índice" es el conjunto de identificadores con su texto y vector, leído directamente de la colección.
- "RNF" (sección 6) y "§n" indican casos que salen de otras secciones de la especificación, no de un criterio de aceptación.

## Matriz de casos de prueba

| ID | Criterio | Tipo | Escenario | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | integración | feliz | Índice inexistente; TXT, CSV, DOCX y PDF de varias páginas, uno en una subcarpeta | Sincronizar con modelo falso y leer la colección | Se crea la carpeta; vectores = chunks = `added`; `reused`=0, `removed`=0; cada uno con identificador único, vector de 1536, texto y `file_name` (§9) |
| CP-02 | CA-01 | integración | borde | Dos archivos con el mismo contenido (mismo nombre en dos subcarpetas), un archivo con un párrafo repetido que genere chunks idénticos y un PDF con dos páginas iguales | Sincronizar dos veces | Un vector por chunk, sin fusiones; la segunda vez `added`=0 y los identificadores son los mismos (§9) |
| CP-03 | CA-01 | integración | borde | Más de 5461 chunks (máximo por operación de Chroma) | Sincronizar; sincronizar otra vez; vaciar `data/` y sincronizar | Se guardan todos, se reutilizan todos y se borran todos, sin error de tamaño de lote |
| CP-04 | CA-01 | integración | borde | `data/` vacía, inexistente, o solo con archivos ocultos, no soportados o sin texto; índice inexistente | Sincronizar | Índice sin vectores, recuento 0/0/0, se avisa y no se llama al modelo (§9) |
| CP-05 | CA-01 | integración | borde | Índice con varios archivos | Vaciar `data/` y sincronizar; repetir borrando la carpeta `data/` | Todos los vectores se borran, `removed` = total anterior, se avisa y no se llama al modelo (§9) |
| CP-06 | CA-02 | integración | feliz | Índice sincronizado en un proceso anterior | En un proceso nuevo, sincronizar sin cambios con modelo falso que cuenta llamadas | 0 llamadas; `added`=0, `removed`=0, `reused`=N; mismo estado del índice |
| CP-07 | CA-02 | integración | borde | Índice sincronizado | Cambiar las fechas de modificación de los archivos; copiar `data/` a otra ruta; sincronizar en cada caso | Todo se reutiliza; 0 llamadas (§7, §9) |
| CP-08 | CA-02 | integración | borde | Índice sincronizado con `data_dir` absoluto y archivos en subcarpetas | Sincronizar indicando la misma carpeta con ruta relativa | Mismos identificadores; 0 llamadas |
| CP-09 | CA-03 | integración | feliz | Un archivo indexado | Sincronizar tres veces en procesos nuevos | Cantidad e identificadores idénticos en las tres |
| CP-10 | CA-03 | unitaria | borde | Los mismos documentos cargados dos veces (los `node_id` originales difieren) | Calcular los identificadores de ambos | Coinciden uno a uno; no cambian con las fechas, el tamaño del archivo ni la ruta del proyecto; cambian al cambiar modelo, ruta relativa, página o texto enviado |
| CP-11 | CA-04 | integración | feliz | Índice sincronizado | Añadir un archivo y sincronizar | El modelo recibe solo los textos del archivo nuevo; `added` = sus chunks, `reused` = anteriores, `removed`=0 |
| CP-12 | CA-04 | integración | borde | Índice sincronizado | Añadir un archivo con el mismo contenido que otro ya indexado | Se embebe igualmente, con vectores nuevos; los anteriores se conservan |
| CP-13 | CA-04 | integración | borde | Índice sincronizado | Añadir un archivo vacío, uno no soportado y uno dañado | Se avisa de los omitidos; 0 llamadas; índice sin cambios |
| CP-14 | CA-05 | integración | feliz | Índice con tres archivos, uno de varias páginas | Borrar ese archivo y sincronizar | Desaparecen solo sus vectores; `removed` = sus chunks; 0 llamadas |
| CP-15 | CA-05 | integración | borde | Índice con dos archivos de igual contenido | Borrar uno y sincronizar | Quedan los vectores del otro; 0 llamadas |
| CP-16 | CA-05 | integración | error | Índice sincronizado; un archivo pasa a ser ilegible | Sincronizar; restaurar el archivo y sincronizar | Primero se avisa y se borran sus vectores; después se embeben de nuevo solo sus chunks (§9) |
| CP-17 | CA-06 | integración | feliz | Archivo de varios chunks indexado | Cambiar una parte del texto y sincronizar | El modelo recibe solo los chunks nuevos; ningún texto antiguo desaparecido queda; total = chunks actuales; recuentos coherentes |
| CP-18 | CA-06 | integración | borde | Índice sincronizado | Renombrar un archivo; en otro caso, moverlo a una subcarpeta | Se borran los anteriores y se embeben de nuevo; total sin cambios (§9) |
| CP-19 | CA-06 | integración | borde | Índice sincronizado con `ChunkingConfig` 512/50 y textos largos y cortos | Sincronizar con 128/20 | Índice = chunks de la nueva configuración; los de texto idéntico se reutilizan, el resto se borra o se embebe (RF-04) |
| CP-20 | CA-06 | integración | borde | Archivo con el mismo párrafo repetido tres veces (chunks idénticos) | Quitar una repetición y sincronizar | Se borra solo el vector sobrante; total = chunks actuales |
| CP-21 | CA-07 | integración | feliz | Al menos 8 chunks de temas distintos; cassette con respuestas reales grabadas, sin cabecera de autorización | Con la red bloqueada, indexar y buscar una frase literal de uno (`top_k`=3) | El chunk que la contiene está entre los 3 primeros; la reproducción compara el cuerpo de la petición; la API key no aparece en el cassette |
| CP-22 | CA-07 | integración | borde | Igual que CP-21; frase literal con tildes y "ñ" de un archivo en una subcarpeta o de una página intermedia de un PDF | Buscar | El chunk correcto está entre los 3 primeros |
| CP-23 | CA-08 | integración | feliz | Índice escrito por un proceso anterior | En un proceso nuevo, obtener el índice y consultar | Devuelve chunks con texto y `file_name`, ordenados por similitud coseno (§11); 0 llamadas para chunks y una para la consulta |
| CP-24 | CA-08 | integración | borde | `Settings.embed_model` global distinto (un mock que falla al usarse) | Consultar el índice devuelto, con modelo inyectado y con el de por defecto | Se usa el modelo del indexado; el de por defecto es `text-embedding-3-small` (RF-05); el global nunca se usa |
| CP-25 | CA-08 | integración | borde | Índice tras borrar y modificar archivos | Consultar pidiendo más resultados que chunks | Solo devuelve chunks actuales, sin texto borrado |
| CP-26 | CA-09 | integración | feliz | Documentos en carpeta temporal; `app.sync_index` redirigido a carpetas temporales con modelo falso | Ejecutar `app.main()` en el primer arranque, sin cambios y tras añadir, modificar y borrar | Termina con código 0; muestra añadidos, reutilizados y borrados correctos en cada caso |
| CP-27 | CA-09 | e2e | feliz | Clon limpio con `data/` de ejemplo y API key válida (manual, gasta crédito) | Ejecutar `python app.py` dos veces | Código 0; la primera añade todo en `chroma_db/` de la raíz; la segunda añade 0 y reutiliza todo |
| CP-28 | CA-09 | integración | borde | `data/` vacía o inexistente; `app.sync_index` redirigido | Ejecutar `app.main()` | Termina con código 0; se avisa, muestra el recuento y no llama al modelo; consultar el índice devuelve una lista vacía (§9) |
| CP-29 | CA-10 | integración | error | Índice sincronizado; modelo que falla con error de la API | Añadir un archivo y sincronizar; repetir además borrando y modificando otro | Se informa el error; estado del índice idéntico al anterior: no se añade ni se borra nada (§9) |
| CP-30 | CA-10 | integración | error | Más de 100 chunks nuevos; el modelo falla en el segundo lote; en otros casos devuelve menos vectores o de otra dimensión | Sincronizar | Se informa el error; no se escribe ningún vector |
| CP-31 | CA-10 | integración | error | Cambios que exigen añadir y borrar; la escritura falla a mitad (en un lote de `add` y, en otro caso, al borrar) | Sincronizar y luego sincronizar sin el fallo | Tras el fallo no falta ningún vector que aún no tenga reemplazo completo; la segunda completa lo que falta, sin duplicados (§9, §11) |
| CP-32 | CA-10 | integración | error | Proceso terminado a la fuerza entre lotes de escritura (más de 5461 chunks) | Sincronizar en un proceso nuevo | El índice abre; queda igual a los chunks actuales, sin duplicados (§9) |
| CP-33 | CA-11 | integración | error | Sin `OPENAI_API_KEY` (ausente, vacía o solo espacios); `load_dotenv` anulado; índice previo | Ejecutar `python app.py` | Mensaje que nombra la variable, código distinto de cero, sin traza; índice intacto |
| CP-34 | CA-11 | unitaria | error | `sync_index` sustituido: `AuthenticationError`, `RateLimitError`, `APIConnectionError` y `APITimeoutError`, con una clave falsa y texto de un documento en el mensaje | Ejecutar `app.main()` | Código distinto de cero; mensaje claro con el tipo de error; ni la clave (tampoco parcial) ni el texto aparecen en salida o logs |
| CP-35 | CA-11 | integración | error | `chroma_db/` con `chroma.sqlite3` sobrescrito con basura; en otro caso, `chroma_db` es un archivo | Ejecutar la sincronización desde `app` en un proceso nuevo | Mensaje que indica la carpeta, código distinto de cero; no se borra ni se reescribe nada (§9) |
| CP-36 | CA-11 | unitaria | error | `sync_index` lanza `OSError` (disco lleno o sin permiso) o `ValueError` (respuesta inválida del modelo, nombre de archivo que no cabe en el chunk) | Ejecutar `app.main()` | Mensaje claro, sin clave ni contenido, y código distinto de cero (RF-07) |
| CP-37 | CA-11 | unitaria | error | `CHUNK_SIZE=abc` o `CHUNK_OVERLAP` mayor que el permitido | Ejecutar `app.main()` | Mensaje de `ConfigError`, código distinto de cero; índice intacto (§9) |
| CP-38 | RNF | integración | seguridad | Proceso nuevo con conexiones de red bloqueadas y registradas; modelo falso | Sincronizar y consultar | Ningún intento de conexión: sin telemetría ni descarga de modelos |
| CP-39 | RNF | integración | seguridad | Documentos con una cadena marcadora; logs en nivel INFO | Sincronizar con éxito y con fallo | La marca y la API key no aparecen en logs ni en mensajes propios |
| CP-40 | RNF | integración | seguridad | Repositorio tras indexar | `git check-ignore` sobre archivos de `chroma_db/`; revisar `git status` | `chroma_db/` está ignorado |
| CP-41 | RNF | integración | borde | `chroma_db/` real ausente o con huella registrada | Ejecutar toda la suite, incluido `tests/test_app.py` | El `chroma_db/` real no se crea ni cambia; no hay llamadas facturables |
| CP-42 | RNF | unitaria | borde | `requirements.txt` | Revisar e instalar en un entorno limpio | `llama-index-vector-stores-chroma==0.7.0` y `chromadb==1.5.9` fijadas con `==`; instala sin conflictos |

No se prueban varios procesos escribiendo a la vez ni la re-indexación con la app en marcha: están fuera de alcance (§3).

## Preguntas abiertas

Ninguna. Decidido: sin documentos, `app.py` termina con código 0 y las consultas devuelven una lista vacía; cualquier fallo de indexado da un mensaje claro; el daño parcial que Chroma no detecta queda fuera de alcance (CP-35 cubre solo lo que Chroma detecta).
