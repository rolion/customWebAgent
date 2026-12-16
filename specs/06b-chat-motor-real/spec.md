# Especificación: conectar el chat al motor real

- **Estado:** Aprobado
- **Fecha:** 2026-12-16
- **Origen:** pedido del usuario; continúa las especificaciones 05 (motor) y 06 (chat).

## 1. Objetivo
`python app.py` responde en el chat desde los documentos de `data/`, con sus fuentes, en lugar del motor falso.

## 2. Alcance
**Incluye:** usar `Conversation` en el chat, que el motor recuerde lo que se ve en pantalla, pruebas y README.
**No incluye:** subir documentos, streaming, guardar conversaciones, cambios en el índice, los prompts o el diseño.

## 3. Requisitos
| ID | Requisito |
|----|-----------|
| RF-01 | El chat responde con el motor real sobre el índice que `app.py` sincroniza al arrancar. |
| RF-02 | El motor recuerda exactamente los turnos visibles: limpiar, deshacer o reintentar los quita de su memoria. Se mantiene el límite de 5 turnos. |
| RF-03 | Los turnos que acabaron en error o aviso no forman parte de la memoria del motor. |
| RF-04 | Cada pestaña tiene su propia conversación. |
| RF-05 | Una configuración inválida (`TOP_K`, API key) detiene el arranque con su mensaje, sin abrir el chat. |
| RF-06 | Si el motor falla al responder, la consola registra solo el tipo de error: ni el mensaje ni la traza, que pueden traer la API key, la pregunta o texto de documentos. |

## 4. Criterios de aceptación
| ID | Requisito | Dado | Cuando | Entonces |
|----|-----------|------|--------|----------|
| CA-01 | RF-01 | la app arrancada | se envía una pregunta | se muestra la respuesta del motor real y sus fuentes |
| CA-02 | RF-02 | una conversación con un turno | se repregunta | el motor recibe ese turno |
| CA-03 | RF-02 | una conversación con turnos | se limpia, se deshace o se reintenta | el motor no recibe los turnos que ya no se ven |
| CA-04 | RF-03 | un turno que mostró el mensaje de error | se repregunta | el motor no recibe ese turno |
| CA-05 | RF-04 | dos conversaciones | se pregunta en una | el motor no recibe turnos de la otra |
| CA-06 | RF-05 | `TOP_K=cero` | se ejecuta `python app.py` | termina con el mensaje y sin abrir el chat |
| CA-07 | RF-06 | un motor que falla | se pregunta | el chat muestra el mensaje amigable y la consola solo el tipo de error |

## 5. Arquitectura
- El historial que muestra Gradio es la única fuente de verdad. No se guarda estado por sesión en el servidor.
- En cada pregunta `app.py` crea una `Conversation` con el índice, un LLM compartido y los turnos visibles.
- `Conversation` admite un historial inicial (`history`).
- El contrato del chat pasa de `ask(pregunta)` a `ask(pregunta, turnos)`, con `turnos` como lista de `(pregunta, respuesta)`. Sustituye al de la especificación 06.
- `ui.py` reconstruye los turnos: una pregunta seguida de respuesta y fuentes cuenta; una seguida de un solo mensaje (error o aviso) no.
- `fake_engine.py` se conserva solo para las pruebas de la interfaz.

## 6. Cambios respecto a lo aprobado
- **Especificación 06:** la consola ya no registra el detalle completo del error (RF-06 de esta spec), y el motor falso deja de usarse en la app (`/error` y `/sinfuentes` solo en pruebas).
- **Especificación 06, RF-08 y CA-10:** conectar el motor ya no es cambiar una sola línea: el contrato suma los turnos y `app.py` crea la conversación.
- **Costo:** cada pregunta gasta crédito de OpenAI (una llamada extra si hay historial).
