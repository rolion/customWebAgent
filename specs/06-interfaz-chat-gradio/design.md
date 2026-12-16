# Diseño de interfaz: Interfaz de chat en Gradio

- **Especificación:** [spec.md](spec.md)
- **Estado:** Aprobado
- **Maqueta:** [ui_mock.py](ui_mock.py)

## 1. Flujo del usuario
1. Abre la app y ve el título y el chat vacío con una indicación.
2. Escribe una pregunta y la envía con Enter o con el botón.
3. Ve su pregunta, un indicador de carga y después la respuesta con sus fuentes.
4. Sigue preguntando; los turnos se acumulan.

## 2. Disposición
Una sola pantalla, a todo lo alto; en móvil se adapta sin cambios.

```
              Custom Web Agent
┌──────────────────────────────────────── [🗑] ┐
│                          ¿Qué dice…? (usuario)│
│ Respuesta                                     │
│ Fuentes:                                      │
│  • manual.pdf                                 │
│  • notas.txt            [copiar][↻][↶]        │
└───────────────────────────────────────────────┘
[ Escribe tu pregunta…                     ] [➤]
```

## 3. Componentes
| Elemento | Componente Gradio | Entrada/Salida | Validación |
|----------|-------------------|----------------|------------|
| Pantalla | `gr.ChatInterface(title="Custom Web Agent")` | | |
| Historial | `gr.Chatbot(show_label=False, placeholder=…, buttons=["copy"], feedback_options=None)` | Salida: Markdown | |
| Pregunta | `gr.Textbox(label="Pregunta", show_label=False, placeholder="Escribe tu pregunta…", submit_btn=True)` | Entrada: texto | `validator`: no vacía y hasta 2000 caracteres |

El `Textbox` no usa `max_length`, para no recortar la pregunta sin avisar.

## 4. Eventos
| Disparador | Acción | Qué cambia en pantalla |
|------------|--------|------------------------|
| Enter o botón enviar | Valida y llama a `ask` | Se agrega la pregunta y luego la respuesta |
| Validación fallida | No se llama al motor | Aviso sobre el campo; el historial no cambia |
| Reintentar | Vuelve a llamar a `ask` con la última pregunta | Se reemplaza la última respuesta |
| Deshacer | Quita el último turno | La pregunta vuelve al campo |
| Papelera | Limpia la conversación | Chat vacío |

Reintentar, deshacer, copiar y la papelera vienen con `ChatInterface`.

## 5. Estados
| Estado | Mensaje |
|--------|---------|
| Vacío | "Haz una pregunta sobre tus documentos." |
| Cargando | Indicador propio de Gradio |
| Éxito | Respuesta y, en un segundo mensaje, "**Fuentes:**" con un archivo por línea, con formato de código para que el nombre se vea tal cual |
| Sin fuentes | Respuesta y, en un segundo mensaje, "Sin fuentes" |
| Error del motor | "No pude responder tu pregunta. Inténtalo de nuevo en unos momentos." |
| Pregunta vacía | "Escribe una pregunta." |
| Pregunta larga | "La pregunta supera los 2000 caracteres." |

## 6. Tema y accesibilidad
- `gr.themes.Soft()`, pasado a `launch()` (así lo pide Gradio 6). Sigue el modo claro u oscuro del sistema.
- Envío con teclado; el campo tiene la etiqueta "Pregunta" aunque no se muestre.
- Los textos propios de Gradio (pie, botones) siguen el idioma del navegador; algunas etiquetas accesibles, como "Copy message", quedan en inglés.

## 7. Trazabilidad
| Requisito | Criterios | Dónde se ve en la interfaz |
|-----------|-----------|----------------------------|
| RF-01 | CA-01 | Pantalla de chat |
| RF-02, RF-03 | CA-02, CA-03 | Burbuja de respuesta |
| RF-04 | CA-04 | Historial |
| RF-05, RF-10 | CA-05, CA-12 | Aviso sobre el campo |
| RF-06 | CA-06 a CA-08 | Mensaje de error en el chat |
| RF-07 | CA-09 | Disparadores escritos en el campo |
| RF-08, RF-09 | CA-10, CA-11 | Sin elemento visual |

## Verificación de la maqueta
Comprobado en el navegador (modo oscuro): vacío, éxito, sin fuentes, error, pregunta en blanco (el historial no cambia) y ancho de móvil. No comprobado: pregunta de más de 2000 caracteres, reintentar, deshacer y modo claro.
