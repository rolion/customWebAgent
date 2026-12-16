# Especificación: Interfaz de chat en Gradio

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** https://trello.com/c/xD6TZm7H/6-6-interfaz-de-chat-en-gradio (tarjeta "[Fase 2] 6. Interfaz de chat en Gradio", tablero "My Web Agent")

## 1. Descripción
Interfaz web de chat, hecha con `gr.ChatInterface`, para hacer preguntas sobre los documentos propios y ver la respuesta junto con los archivos usados como fuente. El motor de preguntas real (tarjeta 5) todavía no existe, así que la interfaz se construye contra un motor falso que cumple el mismo contrato, `ask(pregunta) -> {respuesta, fuentes}`, y se cambia por el real modificando una sola línea.

## 2. Resultado esperado
La persona usuaria ejecuta `python app.py`, abre la dirección local en el navegador, escribe una pregunta y recibe la respuesta con sus fuentes debajo. La conversación se ve completa mientras dure la sesión. Las preguntas vacías no llegan al motor y un fallo del motor se muestra como un mensaje amigable sin tumbar la app.

## 3. Alcance
**Incluye:**
- Pantalla de chat en Gradio lanzada desde `app.py`.
- Motor falso con disparadores para probar éxito, respuesta sin fuentes y error.
- Presentación de las fuentes debajo de cada respuesta.
- Manejo de preguntas vacías y de errores del motor.
- Punto único de conexión para cambiar al motor real.
- README actualizado con cómo abrir el chat y usar los disparadores.

**No incluye:**
- El motor de preguntas real, índice, embeddings o carga de documentos (tarjetas 2 a 5).
- Subir documentos desde la web (tarjeta 7).
- Memoria conversacional: el motor no recibe el historial.
- Guardar conversaciones entre sesiones.
- Autenticación, acceso desde otros equipos o despliegue (tarjeta 8).
- Respuestas en streaming.

## 4. Usuarios y casos de uso
- **Persona usuaria / desarrolladora (local):** hace preguntas, revisa respuestas y fuentes, y relee la conversación.
- **Persona desarrolladora de la tarjeta 5:** conecta el motor real cambiando una línea.

## 5. Requisitos funcionales
| ID | Requisito | Prioridad |
|----|-----------|-----------|
| RF-01 | `python app.py` levanta localmente una interfaz de chat en Gradio, con el título "Custom Web Agent" y textos en español. | Alta |
| RF-02 | Cada pregunta enviada se pasa a `ask(pregunta)` y se muestra `respuesta`. | Alta |
| RF-03 | Debajo de cada respuesta se muestra la lista de `fuentes`; si viene vacía, se muestra el aviso "Sin fuentes". | Alta |
| RF-04 | El historial de la conversación permanece visible durante la sesión. | Alta |
| RF-05 | Una pregunta vacía o solo con espacios no se envía al motor. | Alta |
| RF-06 | Si el motor lanza un error (o devuelve algo que no cumple el contrato), se muestra un mensaje amigable, sin detalles técnicos, y la app sigue funcionando. El detalle se registra en la consola. | Alta |
| RF-07 | Existe un motor falso que cumple el contrato: respuesta fija con fuentes de ejemplo; la pregunta `/sinfuentes` devuelve una respuesta sin fuentes y `/error` lanza una excepción. | Alta |
| RF-08 | Cambiar el motor falso por el real requiere modificar una sola línea. | Alta |
| RF-09 | Se mantiene la validación de `OPENAI_API_KEY` al arrancar (especificación 01, RF-03). | Alta |
| RF-10 | Una pregunta de más de 2000 caracteres (sin contar espacios de los extremos) no se envía al motor y se muestra un aviso con el límite. | Media |

## 6. Requisitos no funcionales
- **Seguridad:** la app escucha solo en la máquina local y sin enlace público (`share=False` explícito), aunque el entorno tenga `GRADIO_SHARE` o `GRADIO_SERVER_NAME`. Ningún mensaje en pantalla expone tracebacks, rutas ni credenciales.
- **Costo:** con el motor falso no se llama a la API de OpenAI; los tests tampoco.
- **Mantenibilidad:** la interfaz depende solo del contrato `ask`, no de una implementación concreta.

## 7. Datos, entradas y salidas
- **Entrada:** texto de la pregunta (se recortan los espacios de los extremos antes de enviarla).
- **Contrato del motor:** `ask(pregunta: str) -> {"respuesta": str, "fuentes": list[str]}`, donde `fuentes` son nombres de archivo.
- **Salida:** un mensaje del asistente con la respuesta y, debajo, otro con "Fuentes:" con un archivo por línea, o "Sin fuentes".
- **Persistencia:** ninguna; al recargar la página se pierde el historial.

## 8. Integraciones y dependencias
- `gradio==6.33.1` (ya en `requirements.txt`).
- Depende de la tarjeta 1 (terminada). La tarjeta 5 sustituirá al motor falso.

## 9. Errores y casos límite
- Pregunta vacía o solo espacios/saltos de línea → no se llama al motor ni se agrega nada al historial; se muestra un aviso para escribir una pregunta.
- El motor lanza una excepción → mensaje amigable en el chat; la siguiente pregunta funciona.
- Pregunta de más de 2000 caracteres → no se llama al motor y se muestra un aviso.
- Respuesta del motor sin las claves o tipos del contrato, o con `respuesta` vacía o solo espacios → igual que un error.
- `fuentes` vacía → "Sin fuentes".
- Fuentes repetidas → cada archivo se muestra una vez, en el orden de llegada.
- Nombres de archivo con caracteres de Markdown (`_`, `*`, `[`) → se muestran tal cual.
- Falta `OPENAI_API_KEY` → la app no arranca (sin cambios).

## 10. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | dependencias instaladas y API key configurada | se ejecuta `python app.py` | la app levanta en una dirección local y muestra el chat en español |
| CA-02 | RF-02, RF-03 | el chat abierto | se envía una pregunta | se muestra la respuesta del motor y debajo cada fuente |
| CA-03 | RF-03 | el chat abierto | el motor devuelve `fuentes` vacía (p. ej. `/sinfuentes`) | debajo de la respuesta aparece "Sin fuentes" |
| CA-04 | RF-04 | ya se envió una pregunta y se respondió | se envía otra | ambas preguntas y respuestas siguen visibles en orden |
| CA-05 | RF-05 | el chat abierto | se envía texto vacío o solo espacios | el motor no se invoca y el historial no cambia |
| CA-06 | RF-06 | el chat abierto | el motor lanza una excepción (p. ej. `/error`) | aparece un mensaje amigable sin detalles técnicos y la consola registra el error |
| CA-07 | RF-06 | ocurrió un error | se envía una pregunta válida | se responde normalmente |
| CA-08 | RF-06 | el motor devuelve un resultado que no cumple el contrato | se envía una pregunta | aparece el mensaje amigable |
| CA-09 | RF-07 | el motor falso | se le pasa una pregunta normal | devuelve `respuesta` no vacía y `fuentes` con al menos un nombre de archivo, sin llamar a la API |
| CA-10 | RF-08 | la interfaz terminada | se quiere usar otro motor que cumpla el contrato | basta con cambiar una línea en `app.py` |
| CA-11 | RF-09 | no hay `OPENAI_API_KEY` | se ejecuta `python app.py` | termina con el mensaje de error actual y no levanta la interfaz |
| CA-12 | RF-10 | el chat abierto | se envía una pregunta de 2001 caracteres | el motor no se invoca y se muestra un aviso con el límite; una de 2000 sí se envía |

## 11. Supuestos
- El historial es solo visual: como el contrato `ask` recibe únicamente la pregunta, el motor no usa turnos anteriores.
- "Durante la sesión" significa mientras la página siga abierta.
- Las fuentes son nombres de archivo (según la tarjeta 5: "lista de archivos fuente usados").
- El diseño visual se define en la etapa de diseño.
- Los nombres de fuente vacíos o solo con espacios se ignoran; si no queda ninguno, se muestra "Sin fuentes".
- Las claves adicionales que devuelva el motor se ignoran.
- La `respuesta` se interpreta como Markdown (con el saneado de Gradio); los nombres de archivo se muestran literalmente.
- Los disparadores del motor falso son exactos (distinguen mayúsculas) y deben ser la pregunta completa.

## 12. Preguntas abiertas
Ninguna.
