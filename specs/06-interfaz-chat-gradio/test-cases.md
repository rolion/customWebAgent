# Casos de prueba: Interfaz de chat en Gradio

- **Especificación:** [spec.md](spec.md)
- **Arquitectura:** [architecture.md](architecture.md)

Las pruebas no llaman a la API de OpenAI (usar una key ficticia como `sk-fake`). En las unitarias, `ask` es un doble de prueba que registra sus llamadas.

## Matriz de casos de prueba

| ID | Criterio | Tipo | Escenario | Precondición y datos | Pasos | Resultado esperado |
|----|----------|------|-----------|----------------------|-------|--------------------|
| CP-01 | CA-01 | e2e | feliz | Dependencias instaladas, `OPENAI_API_KEY` configurada | Ejecutar `python app.py` y abrir la URL impresa | La app levanta en una dirección local y muestra el chat |
| CP-02 | CA-01 | visual | feliz | App abierta | Revisar textos propios de la pantalla (título, descripción, campo de texto, botones, avisos) en el estado inicial y tras una respuesta | Los textos están en español |
| CP-03 | CA-01 | integración | seguridad | `launch` sustituido por un doble, o app en marcha | Arrancar y revisar los argumentos de `launch` o el socket en escucha | Escucha solo en `127.0.0.1`; no se genera enlace público |
| CP-04 | CA-01 | integración | seguridad | Variables de entorno `GRADIO_SHARE=True` y `GRADIO_SERVER_NAME=0.0.0.0` | Arrancar la app | Igual que CP-03: las variables de entorno no abren la app ni crean enlace público (sección 6) |
| CP-05 | CA-02 | unitaria | feliz | `ask` devuelve `{"respuesta": "Hola", "fuentes": ["a.pdf", "b.txt"]}` | Llamar `responder("pregunta", ask)` | `ask` se llama una vez con `"pregunta"`; la salida contiene "Hola", debajo "Fuentes:" y un archivo por línea en ese orden |
| CP-06 | CA-02 | unitaria | borde | Entrada `"  \n pregunta \t "` | Llamar `responder` | `ask` recibe exactamente `"pregunta"` |
| CP-07 | CA-02 | unitaria | borde | `fuentes = ["b.txt", "a.pdf", "b.txt", "a.pdf"]` | Llamar `responder` | Cada archivo aparece una sola vez, en el orden `b.txt`, `a.pdf` |
| CP-08 | CA-02 | unitaria | borde | Fuentes `mi_archivo_v2.pdf`, `*nota*.txt`, `[borrador](x).md` | Llamar `responder` | Los caracteres de Markdown quedan escapados |
| CP-09 | CA-02 | visual | borde | App con un motor de prueba que devuelve las fuentes de CP-08 | Enviar una pregunta | Los nombres se ven tal cual, sin cursiva, negrita, enlaces ni barras de escape visibles; una fuente por línea, debajo de la respuesta |
| CP-10 | CA-02 | e2e | feliz | App abierta con el motor falso | Enviar una pregunta normal con Enter y otra con el botón de enviar | Cada una muestra la respuesta y sus fuentes debajo |
| CP-11 | CA-02 | e2e | borde | App abierta | Enviar un texto muy largo (p. ej. 100 000 caracteres) y luego una pregunta normal | La app no se cae y la pregunta normal se responde. El texto largo no llega al motor y se muestra el aviso del límite |
| CP-12 | CA-03 | unitaria | feliz | `ask` devuelve `fuentes: []` | Llamar `responder` | La salida contiene la respuesta y debajo "Sin fuentes", sin la lista "Fuentes:" |
| CP-13 | CA-03 | e2e | feliz | App abierta con el motor falso | Enviar `/sinfuentes` | Debajo de la respuesta aparece "Sin fuentes" |
| CP-14 | CA-03 | unitaria | borde | Motor falso; entrada `"  /sinfuentes  "` | Llamar `responder` con el motor falso | La entrada se recorta y activa el disparador: "Sin fuentes" |
| CP-15 | CA-04 | e2e | feliz | App abierta | Enviar dos o más preguntas distintas seguidas, incluida una repetida | Todas las preguntas y respuestas siguen visibles en orden; cada respuesta conserva sus propias fuentes |
| CP-16 | CA-04 | e2e | borde | App abierta | Enviar una pregunta, luego `/sinfuentes`, luego `/error`, luego otra | El historial conserva los cuatro turnos sin alterar los anteriores |
| CP-17 | CA-04 | e2e | borde | Motor de prueba lento (unos segundos) | Enviar una pregunta y, antes de la respuesta, intentar enviar otra (Enter repetido) | No se pierden ni duplican mensajes y cada respuesta queda bajo su pregunta |
| CP-18 | CA-04 | e2e | borde | App abierta en dos pestañas | Alternar preguntas distintas en ambas | Cada pestaña muestra solo su propia conversación |
| CP-19 | CA-04 | e2e | borde | Conversación con una respuesta | Usar el botón de reintentar, si la interfaz lo muestra | El resto del historial sigue visible y sin duplicados; la respuesta reintentada conserva el formato |
| CP-20 | CA-05 | unitaria | error | Entradas `""`, `"   "`, `"\n\n"`, `"\t \n"` | Llamar `responder` con cada una | `ask` no se invoca |
| CP-21 | CA-05 | e2e | error | App abierta recién cargada, motor de prueba que registra llamadas | Enviar vacío y solo espacios, con Enter y con el botón | El motor no se invoca, no se agrega ninguna burbuja y se muestra un aviso para escribir una pregunta |
| CP-22 | CA-05 | e2e | borde | Ya hay una pregunta respondida | Enviar solo espacios varias veces | El historial queda idéntico: no se vuelve a agregar ni a enviar la pregunta anterior; el motor no recibe llamadas nuevas |
| CP-23 | CA-05 | e2e | borde | Tras el aviso de pregunta vacía | Enviar una pregunta válida | Se responde normalmente; el campo no queda bloqueado |
| CP-24 | CA-05 | integración | borde | App en marcha | Llamar al endpoint `/chat` de la API con texto en blanco | El motor no se invoca |
| CP-25 | CA-06 | unitaria | error | `ask` lanza `RuntimeError("fallo en C:\\secreto\\x.py sk-fake")`; captura de logs | Llamar `responder` | Devuelve el mensaje amigable, sin el texto de la excepción, rutas, credenciales ni traceback; no propaga la excepción; el log incluye el error |
| CP-26 | CA-06 | unitaria | error | `ask` lanza `TimeoutError`, `ConnectionError` y `KeyError` (simulan un servicio externo) | Llamar `responder` con cada una | Mismo resultado que CP-25 |
| CP-27 | CA-06 | e2e | seguridad | App abierta con el motor falso | Enviar `/error` | Aparece el mensaje amigable en el chat, sin detalles técnicos en pantalla; la consola muestra el detalle del error |
| CP-28 | CA-07 | unitaria | feliz | `ask` falla en la primera llamada y responde en la segunda | Llamar `responder` dos veces | La segunda devuelve la respuesta normal |
| CP-29 | CA-07 | e2e | borde | App abierta | Enviar `/error` varias veces seguidas y luego una pregunta válida | Cada error muestra el mensaje amigable y la pregunta válida se responde |
| CP-30 | CA-08 | unitaria | error | `ask` devuelve `None`, un texto, una lista, `{}`, solo `respuesta`, solo `fuentes` | Llamar `responder` con cada caso | Mensaje amigable y registro en el log |
| CP-31 | CA-08 | unitaria | borde | `respuesta` igual a `None` o `123`; `fuentes` igual a `None`, `"a.pdf"`, `("a.pdf",)`, `["a.pdf", 1]`, `[None]` | Llamar `responder` con cada caso | Mensaje amigable; un `fuentes` de tipo texto no se muestra carácter por carácter |
| CP-32 | CA-08 | e2e | error | App con un motor de prueba que incumple el contrato una vez | Enviar dos preguntas | La primera muestra el mensaje amigable; la segunda se responde normalmente |
| CP-33 | CA-09 | unitaria | feliz | Motor falso, sin red y sin `OPENAI_API_KEY` | Llamar `ask("¿Qué dice el documento?")` | `respuesta` es un texto no vacío y `fuentes` una lista de al menos un nombre de archivo; no hay llamadas a la API |
| CP-34 | CA-09 | unitaria | borde | Motor falso | Llamar `ask("/sinfuentes")` y `ask("/error")` | La primera devuelve `respuesta` y `fuentes == []`; la segunda lanza una excepción |
| CP-35 | CA-09 | unitaria | borde | Motor falso; preguntas que contienen un disparador dentro de otro texto (`"qué es /error"`) | Llamar `ask` | Se tratan como preguntas normales (RF-07: el disparador es la pregunta) |
| CP-36 | CA-10 | integración | feliz | Motor alternativo que cumple el contrato, con respuesta reconocible | Pasarlo a `build_ui` e invocar el chat | La interfaz usa ese motor sin cambiar `ui.py` |
| CP-37 | CA-10 | integración | borde | `app.py` final | Cambiar solo la línea que importa `ask` por el motor alternativo y arrancar | La app responde con el motor alternativo; no hace falta tocar otra línea |
| CP-38 | CA-11 | unitaria | error | `load_config` lanza `ConfigError`; `build_ui` sustituido por un doble | Llamar `app.main()` | Sale con código distinto de cero, imprime el mensaje actual y no llama a `build_ui` ni a `launch` |
| CP-39 | CA-11 | e2e | error | Sin `OPENAI_API_KEY` en el entorno ni en ningún `.env` de la carpeta o sus carpetas superiores (en un worktree, `load_dotenv` puede encontrar el del repositorio principal) | Ejecutar `python app.py`, también con `OPENAI_API_KEY="   "` | Termina con el mensaje de error actual y no queda ningún servidor escuchando |
| CP-40 | CA-11 | unitaria | borde | `OPENAI_API_KEY` configurada; `build_ui` sustituido | Ejecutar `pytest` | La suite termina sin levantar un servidor ni quedar bloqueada; `main()` construye y lanza la interfaz una vez |
| CP-41 | CA-12 | unitaria | borde | Preguntas de 2000 y 2001 caracteres, y de 2000 rodeada de espacios | Llamar `responder` con cada una | Las de 2000 se envían al motor; la de 2001 no, y devuelve el aviso con el límite |
| CP-42 | CA-12 | e2e | error | App abierta | Enviar una pregunta de 2001 caracteres | Aviso con el límite; el motor no se invoca y el historial no cambia |
| CP-43 | CA-08 | unitaria | borde | `respuesta` igual a `""` o `"   "` | Llamar `responder` | Mensaje amigable y registro en el log |
| CP-44 | CA-03 | unitaria | borde | `fuentes = ["", "  "]`; `respuesta` válida y una clave adicional | Llamar `responder` | Los nombres vacíos y la clave adicional se ignoran; muestra "Sin fuentes" |

## Preguntas abiertas

Ninguna: resueltas en las secciones 9 a 11 de la especificación.
