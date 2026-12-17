# Casos de prueba: Subir documentos desde la web

- **Especificación:** [spec.md](spec.md)
- **Arquitectura:** [architecture.md](architecture.md)

Condiciones comunes: `data/` y `chroma_db/` temporales, `FakeEmbedding` (registra los textos embebidos), LLM falso y sin API key. Solo los casos visuales y e2e usan el navegador, también con modelos falsos y carpetas temporales. "Sin restos" significa: ni archivo nuevo en `data/` ni vectores nuevos en el índice.

| ID | Criterio | Tipo | Escenario | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | integración | feliz | Índice con un documento; un PDF, un TXT, un DOCX y un CSV válidos y distintos | Subir cada uno | Cada uno queda en la raíz de `data/` con su contenido byte a byte, tiene vectores y el resultado lo da por indexado con su nombre |
| CP-02 | CA-01 | unitaria | borde | `A.PDF`, `b.Txt`, `c.DOCX`, `d.CsV` válidos; un TXT con BOM y tildes | Subirlos | Todos se aceptan |
| CP-03 | CA-01 | e2e | borde | App abierta en el navegador; nombres con espacios, tildes, `ñ`, paréntesis, `#` y `&` | Subirlos por el componente real | El nombre en `data/`, en la confirmación y en las fuentes es el original (Gradio no lo altera) |
| CP-04 | CA-01 | unitaria | seguridad | Rutas o nombres con `..\`, `../`, ruta absoluta y `C:x.txt` | Llamar a la función de subida | Nada se escribe fuera de `data/` ni se sobrescribe (se usa solo el nombre base) |
| CP-05 | CA-01 | unitaria | error | Nombres problemáticos en Windows: `CON.txt`, nombre de 250 caracteres, nombre demasiado largo para `CHUNK_SIZE` (`ValueError` al dividir) | Subirlos | No hay excepción sin capturar; cada uno termina indexado y confirmado, o rechazado con mensaje y sin restos (un nombre no válido o demasiado largo se rechaza) |
| CP-06 | CA-01 | unitaria | seguridad | Nombre válido con sintaxis Markdown o HTML (`` a`[x](y)`.txt ``, `**a** & <b>.txt` donde el sistema lo permita) | Formatear el resultado | El nombre se muestra literal; no se interpreta como enlace, HTML ni formato |
| CP-07 | CA-01 | unitaria | seguridad | Un aceptado, un rechazo y un fallo de embeddings cuya excepción contiene la ruta temporal y `sk-...` | Capturar mensajes y logs | La pantalla no muestra rutas locales, trazas ni credenciales; los logs no incluyen la API key ni texto de documentos |
| CP-08 | CA-01 | unitaria | borde | Historial con preguntas respondidas y una subida hecha entre ellas | Subir y preguntar de nuevo | Los avisos de subida no entran en los turnos que recibe el motor |
| CP-09 | CA-01 | unitaria | borde | Componente de subida sin archivos (`None` o lista vacía) | Invocar el manejador | Sin error, sin escritura y sin llamadas al modelo |
| CP-10 | CA-01 | visual | feliz | App en escritorio y ancho móvil, tema claro y oscuro | Subir un archivo y luego varios, con resultados mixtos y nombres largos | El componente y los avisos se ven junto al chat, legibles, sin tapar ni deformar la conversación; hay señal de proceso mientras indexa |
| CP-11 | CA-01 | integración | seguridad | App construida con la subida | Arrancar con `launch` simulado y con variables `GRADIO_*` que abrirían el acceso | Sigue en `127.0.0.1` y sin `share` |
| CP-12 | CA-02 | integración | feliz | Motor ya creado con el índice antiguo; TXT con un dato único | Subir y preguntar con el mismo motor, sin recrearlo | El archivo aparece entre las fuentes |
| CP-13 | CA-02 | integración | borde | `data/` vacía al arrancar (índice sin vectores) | Subir un archivo y preguntar | La respuesta usa su contenido y lo cita |
| CP-14 | CA-02 | integración | borde | PDF de varias páginas con el dato en la página 2 | Subir y preguntar | La fuente es `archivo.pdf (p. 2)`, sin ruta local |
| CP-15 | CA-02 | e2e | feliz | App abierta | Subir por la web y preguntar en la misma pantalla | La siguiente respuesta cita el archivo, sin recargar ni reiniciar |
| CP-16 | CA-03 | integración | feliz | Índice con 2 documentos; foto de ids, textos y vectores | Subir un tercero | Solo se embeben sus chunks; las entradas previas quedan idénticas |
| CP-17 | CA-03 | integración | borde | Índice con documentos; además un archivo copiado y otro borrado a mano en `data/` con la app abierta | Subir un archivo | No se embebe el copiado ni se borran los vectores del borrado |
| CP-18 | CA-03 | integración | borde | Archivo que genera más chunks que el lote máximo de Chroma (forzado a 2), con párrafos repetidos | Subir | Se indexan todos los chunks, sin colisión de ids |
| CP-19 | CA-03 | integración | borde | Vectores en el índice de `x.txt`, borrado a mano de `data/` con la app abierta | Subir otro `x.txt` que comparte el primer chunk; repetir con fallo de embeddings o escritura | Los vectores antiguos de `x.txt` se borran al indexar el nuevo; los de otros archivos no cambian, tampoco al deshacer |
| CP-20 | CA-04 | integración | feliz | PDF, TXT, DOCX y CSV subidos; uno con sufijo | `sync_index` en un proceso nuevo | 0 añadidos y 0 borrados por ellos; no se llama al modelo |
| CP-21 | CA-04 | integración | borde | Proceso terminado a mitad de `add_file` (copia en `data/`, parte de los lotes escrita) | Arrancar y sincronizar | Se embeben solo los chunks que faltaban y el archivo queda completo, sin duplicados |
| CP-22 | CA-05 | unitaria | error | `foto.png`, `datos.zip`, `LEEME` (sin extensión), `a.txt.exe`, `a.doc` | Subir | Mensaje con los formatos admitidos; sin restos ni llamadas al modelo |
| CP-23 | CA-06 | unitaria | borde | `MAX_UPLOAD_MB=1`; TXT de 1 048 575, 1 048 576 y 1 048 577 bytes | Subir cada uno | Los dos primeros se aceptan; el tercero se rechaza indicando el límite, sin llamadas ni restos |
| CP-24 | CA-06 | unitaria | borde | Variable ausente; archivos de 10 485 760 y 10 485 761 bytes | Cargar la configuración y validar el tamaño | Límite 10: el primero pasa y el segundo se rechaza |
| CP-25 | CA-06 | unitaria | borde | Límite 1; dos archivos válidos de 0,8 MB en la misma subida | Subir | Ambos se aceptan: el límite es por archivo |
| CP-26 | CA-06 | e2e | error | App con límite 1; archivo de 20 MB | Subir por la web | Aparece el rechazo en español con el límite, no un error genérico de Gradio |
| CP-27 | CA-07 | unitaria | error | TXT de 0 bytes, TXT solo con espacios o saltos, CSV solo con comas, DOCX sin texto, PDF escaneado o en blanco | Subir | "No se pudo leer texto"; sin restos ni llamadas |
| CP-28 | CA-07 | unitaria | error | PDF y DOCX truncados, binario renombrado a `.pdf`, PDF protegido con contraseña, TXT y CSV en Latin-1 o UTF-16 | Subir | Mensaje de ilegible; sin restos ni llamadas; los logs no incluyen el contenido |
| CP-29 | CA-07 | unitaria | seguridad | `.env`, `.notas.txt`, `.txt`, `..txt` | Subir | Rechazo por el nombre; sin restos; `data/` y archivos ocultos previos no cambian |
| CP-30 | CA-08 | unitaria | error | `MAX_UPLOAD_MB` = `0`, `-1`, `abc`, `1.5`, `10MB` | `load_upload_config()` | `ConfigError` que nombra la variable |
| CP-31 | CA-08 | unitaria | borde | `MAX_UPLOAD_MB` = `1`, ` 25 `, `100000` | `load_upload_config()` | Se aceptan con esos valores (vacío usa 10) |
| CP-32 | CA-08 | integración | error | `MAX_UPLOAD_MB=0` y luego `abc`; API key falsa | Ejecutar `app.py` en un proceso nuevo | Mensaje claro, código distinto de cero, sin traza; no se llama a `sync_index` ni se abre la interfaz |
| CP-33 | CA-09 | integración | feliz | Archivo ya subido | Subirlo otra vez, dos veces seguidas | Rechazo por duplicado con su nombre; sin copia `(2)`, sin llamadas y vectores iguales |
| CP-34 | CA-09 | integración | borde | Subida múltiple con dos archivos idénticos (mismo nombre y distinto nombre) | Subirlos juntos | El primero se indexa; el segundo se rechaza nombrando al primero |
| CP-35 | CA-09 | integración | borde | Dos subidas simultáneas del mismo archivo (dos hilos) | Lanzarlas a la vez | Una se indexa y otra se rechaza por duplicado; un solo archivo y un solo juego de vectores |
| CP-36 | CA-09 | e2e | borde | Archivo ya subido en la sesión | Volver a elegir el mismo archivo en el componente | La subida se procesa de nuevo y muestra el rechazo (el componente no se queda bloqueado) |
| CP-37 | CA-10 | unitaria | feliz | Documentos precargados en la raíz y en `sub/` | Subir su contenido con otro nombre, y con otra extensión admitida | Rechazo nombrando el existente, sin ruta local; sin llamadas |
| CP-38 | CA-10 | unitaria | borde | Archivo copiado a mano en `data/` con la app abierta, aún sin indexar | Subir el mismo contenido | Rechazo por duplicado (también si el existente no tiene texto) |
| CP-39 | CA-10 | unitaria | borde | Archivo que difiere en 1 byte de uno existente (mismo tamaño) | Subirlo | No se considera duplicado; se indexa |
| CP-40 | CA-11 | integración | feliz | `informe.txt` indexado; subir un `informe.txt` distinto | Subir | Se guarda `informe (2).txt`, la UI lo dice; original y sus vectores intactos; las fuentes distinguen ambos |
| CP-41 | CA-11 | unitaria | borde | Existen `informe.txt` e `informe (2).txt`; luego un nombre con hueco (`informe.txt` e `informe (3).txt`) | Subir un tercer contenido | Se usa un sufijo libre (`(3)` en el primer caso, `(2)` en el segundo) sin sobrescribir |
| CP-42 | CA-11 | unitaria | borde | Existe `informe.txt`; subir `INFORME.TXT` distinto en Windows | Subir | El original no se sobrescribe; el nuevo recibe sufijo y conserva su extensión |
| CP-43 | CA-11 | integración | borde | Dos subidas simultáneas con el mismo nombre y contenido distinto | Lanzarlas a la vez | Dos archivos distintos (uno con sufijo), ambos completos e indexados |
| CP-44 | CA-11 | unitaria | error | Existe `informe.txt`; falla el modelo al subir otro distinto | Subir | No queda `informe (2).txt`; el original y sus vectores siguen; al reintentar se usa `(2)` |
| CP-45 | CA-12 | integración | feliz | Un TXT válido y un PNG | Subirlos a la vez, en ambos órdenes | El válido se indexa; dos resultados, cada uno con su nombre |
| CP-46 | CA-12 | integración | error | Cinco archivos: válido, demasiado grande, dañado, uno cuyo embedding falla, válido | Subirlos juntos | Cinco resultados en orden; los dos válidos quedan indexados y los demás sin restos |
| CP-47 | CA-12 | unitaria | borde | 50 archivos pequeños válidos | Subirlos juntos | Todos se procesan e informan; no hay límite de cantidad |
| CP-48 | CA-13 | integración | error | El modelo lanza timeout, `AuthenticationError`, 429 y conexión caída; respuesta con dimensión o cantidad incorrecta | Subir | Mensaje amigable sin detalles técnicos; sin restos; no sale excepción de la función de subida |
| CP-49 | CA-13 | integración | error | Lote máximo 2; fallo al escribir el segundo lote en Chroma, también como `BaseException` de Chroma | Subir | Se borra lo ya añadido y la copia; los demás vectores no cambian |
| CP-50 | CA-13 | unitaria | error | Falla la copia a `data/` (permiso denegado o disco lleno, con archivo parcial) | Subir | Mensaje amigable; sin archivo parcial ni vectores |
| CP-51 | CA-13 | integración | borde | Tras un fallo, el modelo vuelve a funcionar | Preguntar y luego reintentar la misma subida | El chat responde; el reintento indexa con el nombre original y no lo rechaza como duplicado |
| CP-52 | CA-13 | e2e | error | App abierta con el modelo de embeddings fallando | Subir un archivo y luego preguntar | Aviso amigable en pantalla y el chat sigue respondiendo |

## Comprobación transversal

- La suite por defecto pasa sin `OPENAI_API_KEY` y no crea ni modifica nada en `data/` ni `chroma_db/` reales.
- `requirements.txt` no cambia.
- CA-02 con la API real de OpenAI no es necesario en la suite por defecto.

## Preguntas abiertas

Ninguna. PA-01 a PA-10 se resolvieron en la sección 11 de [spec.md](spec.md); PA-11 (dónde se muestran los resultados) se define en el diseño.
