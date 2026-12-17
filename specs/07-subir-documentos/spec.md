# Especificación: Subir documentos desde la web

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/C6dbJZgB/7-fase-5-7-subir-documentos-desde-la-web (tarjeta "[Fase 5] 7. Subir documentos desde la web", tablero "My Web Agent")

## 1. Descripción
Fase 5 de "My Web Agent". La persona usuaria sube archivos desde la interfaz web; cada uno se guarda en `data/`, se indexa en Chroma sin rehacer el resto del índice y queda disponible para preguntar sobre él sin reiniciar la app. Bloquea la tarjeta 8.

## 2. Resultado esperado
Desde la pantalla del chat, la persona elige uno o varios archivos. Por cada uno ve si se indexó (con su nombre) o por qué se rechazó. La siguiente pregunta sobre su contenido lo cita como fuente, y al reiniciar la app sigue indexado sin volver a pagar embeddings.

## 3. Alcance
**Incluye:**
- Componente de subida de archivos (`gr.File`) junto al chat.
- Indexado incremental del archivo subido.
- Validación de formato, tamaño y contenido, y detección de duplicados.
- Variable `MAX_UPLOAD_MB` en `.env`.
- README y `.env.example` actualizados.

**No incluye:**
- Ver, listar, descargar o borrar documentos desde la web.
- Reemplazar un documento existente desde la web.
- Subir carpetas o archivos comprimidos.
- OCR o formatos distintos de PDF, TXT, DOCX y CSV.
- Autenticación, acceso desde otros equipos o despliegue (tarjeta 8).

## 4. Usuarios y casos de uso
- **Persona usuaria (local):** agrega documentos sin tocar carpetas ni reiniciar, y pregunta sobre ellos.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | La interfaz permite subir uno o varios archivos a la vez. | Alta |
| RF-02 | Cada archivo aceptado se guarda en la raíz de `data/` y se indexa; la UI confirma con el nombre con el que quedó guardado. | Alta |
| RF-03 | Indexar un archivo subido pide embeddings solo de sus chunks y no modifica los demás vectores. | Alta |
| RF-04 | Lo subido se puede consultar de inmediato, sin reiniciar, y se cita como fuente. | Alta |
| RF-05 | Se rechazan, con un mensaje que dice el motivo: formato no soportado, tamaño mayor al límite, archivo sin texto extraíble o ilegible, y nombre que empieza con `.`. | Alta |
| RF-06 | El límite de tamaño se configura con `MAX_UPLOAD_MB` (entero de 1 o más; por defecto 10; 1 MB = 1 048 576 bytes). | Alta |
| RF-07 | Si el contenido es idéntico al de un documento de `data/` (con el mismo u otro nombre), se rechaza indicando cuál, sin generar embeddings. | Alta |
| RF-08 | Si el nombre ya existe con contenido distinto, se conservan ambos: el nuevo se guarda con sufijo (`informe (2).pdf`, `(3)`, …) y la UI lo indica. | Alta |
| RF-09 | En una subida múltiple, cada archivo se procesa y se informa por separado; el fallo de uno no afecta a los demás. | Alta |
| RF-10 | Si el indexado de un archivo falla, no quedan ni el archivo en `data/` ni vectores suyos, se muestra un mensaje amigable y la app sigue funcionando. | Alta |

## 6. Requisitos no funcionales
- **Seguridad:** la app sigue escuchando solo en la máquina local. El nombre del archivo nunca permite escribir fuera de `data/`. Los mensajes en pantalla no muestran rutas locales, trazas ni credenciales; los logs no incluyen la API key ni texto de documentos.
- **Costo:** un archivo rechazado no genera llamadas de embeddings.
- **Consistencia:** tras reiniciar, la sincronización reutiliza los vectores de lo subido (0 añadidos por ellos).
- **Pruebas:** la suite por defecto no usa API key, no gasta crédito ni escribe en `data/` o `chroma_db/` reales.
- Sin dependencias nuevas.

## 7. Datos, entradas y salidas
- **Entrada:** uno o varios archivos `.pdf`, `.txt`, `.docx` o `.csv` (la extensión no distingue mayúsculas; TXT y CSV en UTF-8).
- **Salida:** un resultado por archivo (indexado, con su nombre final; o rechazado, con el motivo).
- **Persistencia:** el archivo en `data/` (ignorado por git) y sus chunks en `chroma_db/`.

## 8. Integraciones y dependencias
- Depende de las tarjetas 4 (índice) y 6 (interfaz), terminadas.
- API de embeddings de OpenAI (`text-embedding-3-small`).

## 9. Errores y casos límite
| Caso | Comportamiento |
|------|----------------|
| Extensión no soportada o sin extensión | Rechazo: formatos admitidos |
| Tamaño mayor al límite | Rechazo indicando el límite; justo en el límite se acepta |
| Archivo vacío, dañado, escaneado o TXT/CSV no UTF-8 | Rechazo: no se pudo leer texto; no queda en `data/` |
| Contenido idéntico a un documento existente | Rechazo indicando su nombre |
| Mismo nombre, contenido distinto | Se guarda con sufijo; el original no cambia |
| Dos archivos iguales en la misma subida | El primero se indexa; el segundo se rechaza por duplicado |
| Falla la API de embeddings o la escritura | Mensaje amigable para ese archivo; sin restos; se puede reintentar |
| La app se cierra a mitad de un indexado | El próximo arranque sincroniza `data/` y completa lo que falte |
| `MAX_UPLOAD_MB` inválido | La app no arranca y explica el error |

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01, RF-02 | el chat abierto | se sube un archivo soportado | queda en `data/`, se indexa y la UI confirma su nombre |
| CA-02 | RF-04 | un archivo recién subido | se pregunta por algo que solo está en él | el archivo aparece entre las fuentes, sin reiniciar |
| CA-03 | RF-03 | un índice con documentos | se sube un archivo nuevo | solo se embeben sus chunks y los vectores anteriores no cambian |
| CA-04 | RF-03 | un archivo subido | se reinicia la app | la sincronización no lo vuelve a embeber ni lo borra |
| CA-05 | RF-05 | el chat abierto | se sube un formato no soportado | mensaje claro; no se guarda ni se embebe |
| CA-06 | RF-05, RF-06 | un límite configurado | se sube un archivo que lo supera en 1 byte | se rechaza indicando el límite; uno de tamaño exacto se acepta |
| CA-07 | RF-05 | el chat abierto | se sube un archivo vacío, dañado, sin texto o cuyo nombre empieza con `.` | mensaje claro; no queda en `data/` ni hay vectores |
| CA-08 | RF-06 | `MAX_UPLOAD_MB` con un valor no válido (`0`, `abc`) | se ejecuta `app.py` | termina con un mensaje claro y código distinto de cero |
| CA-09 | RF-07 | un archivo ya subido | se sube otra vez | se rechaza como duplicado; los vectores no cambian y no se llama al modelo |
| CA-10 | RF-07 | un documento en `data/` | se sube el mismo contenido con otro nombre | se rechaza indicando el nombre existente |
| CA-11 | RF-08 | existe `informe.txt` | se sube un `informe.txt` distinto | se guarda como `informe (2).txt`, la UI lo dice y el original y sus vectores no cambian |
| CA-12 | RF-01, RF-09 | el chat abierto | se suben a la vez un archivo válido y uno no soportado | el válido se indexa y cada uno muestra su resultado |
| CA-13 | RF-10 | el modelo de embeddings falla | se sube un archivo | mensaje amigable sin detalles técnicos; no quedan archivo ni vectores; el chat sigue respondiendo |

## 11. Supuestos
- MB significa 1 048 576 bytes.
- No hay límite de cantidad de archivos por subida; el límite es por archivo.
- Se compara el contenido byte a byte con los documentos soportados de `data/` y sus subcarpetas.
- Un documento copiado a mano en `data/` con la app abierta cuenta como existente aunque se indexe en el próximo arranque.
- Los avisos de subida no se guardan en el historial del chat ni llegan al motor.
- De un nombre con rutas solo se usa el nombre base.
- Un nombre que el sistema no admite, o demasiado largo (también con el sufijo), se rechaza indicando que el nombre no es válido; no se acorta.
  - Limitación comprobada al implementar: Gradio actúa antes de que la app reciba el archivo. Puede quitar símbolos del nombre (como `$`, `{`, `}` o el acento grave), cambiar un nombre reservado (`CON.txt` llega como `_CON.txt`) y recortar uno de más de 200 bytes. En esos casos la app guarda el nombre recibido y el aviso lo muestra; no puede rechazarlo.
- `MAX_UPLOAD_MB` vacío usa 10, como las demás variables.
- Si quedan vectores de un archivo borrado a mano y se sube otro con el mismo nombre, esos vectores antiguos se borran al indexar el nuevo.
- Los duplicados se buscan en los archivos visibles y soportados; los ocultos no cuentan. El duplicado se informa aunque el existente no tenga texto.
- El sufijo solo evita choques de nombre en la raíz de `data/`, sin distinguir mayúsculas; un nombre usado solo en una subcarpeta no lo requiere.
- Si incumple varias reglas se informa la primera: nombre, formato, tamaño, duplicado, sin texto.
- Si además falla el borrado al deshacer, se muestra el mismo mensaje amigable y se registra el tipo de error; el próximo arranque sincroniza.
- Mientras se indexa se puede seguir preguntando; cerrar o recargar la pestaña no cancela el indexado.

## 12. Preguntas abiertas
Ninguna.
