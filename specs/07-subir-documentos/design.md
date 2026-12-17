# Diseño de interfaz: Subir documentos desde la web

- **Especificación:** [spec.md](spec.md)
- **Estado:** Aprobado
- **Maqueta:** [ui_mock.py](ui_mock.py)

## 1. Flujo del usuario
1. En el panel lateral "Documentos", suelta uno o varios archivos, o hace clic para elegirlos. La subida empieza sola.
2. Ve un indicador de proceso donde aparecerán los resultados. El chat sigue disponible.
3. Ve una línea por archivo: indexado o rechazado, con el motivo.
4. El componente queda vacío para subir más; pregunta en el chat sobre lo subido.

## 2. Disposición
```
┌─ Documentos ─── [‹] ┬──────── Custom Web Agent ────────┐
│ PDF, TXT, DOCX o    │                                  │
│ CSV, hasta 10 MB    │              chat                │
│ ┌─────────────────┐ │                                  │
│ │ Soltar archivos │ │                                  │
│ └─────────────────┘ │                                  │
│ • ✅ `a.pdf`: …     │                                  │
│ • ❌ `foto.png`: …  │ [ Escribe tu pregunta…     ] [➤] │
└─────────────────────┴──────────────────────────────────┘
```
En móvil el panel se superpone al chat; se cierra y se vuelve a abrir con la flecha.

## 3. Componentes
| Elemento | Componente Gradio | Entrada/Salida | Validación |
|----------|-------------------|----------------|------------|
| Chat | El `gr.ChatInterface` actual, sin cambios | | |
| Panel | `gr.Sidebar(label="Documentos")`, dentro del `ChatInterface` | | |
| Ayuda | `gr.Markdown` con formatos y el límite configurado | Salida | |
| Subida | `gr.File(label="Subir documentos", file_count="multiple", height=180)` | Entrada: rutas temporales | En el servidor; sin `file_types` |
| Resultados | `gr.Markdown` | Salida: una línea por archivo | |

## 4. Eventos
| Disparador | Acción | Qué cambia en pantalla |
|------------|--------|------------------------|
| `upload` del `gr.File` (`api_visibility="private"`, `show_progress_on` los resultados) | Procesa los archivos en orden | Se vacía el componente y los resultados anteriores se reemplazan |

## 5. Estados
Cada nombre va como código en línea, para que se muestre tal cual.

| Estado | Mensaje |
|--------|---------|
| Vacío | Solo la ayuda y el componente |
| Cargando | Indicador propio de Gradio sobre los resultados |
| Indexado | ✅ `a.pdf`: indexado. |
| Indexado con sufijo | ✅ `a.pdf`: indexado como `a (2).pdf`, porque ya había otro archivo con ese nombre. |
| Nombre no válido | ❌ `.env`: el nombre del archivo no es válido. |
| Formato | ❌ `foto.png`: formato no soportado. Usa PDF, TXT, DOCX o CSV. |
| Tamaño | ❌ `a.pdf`: supera el límite de 10 MB. |
| Duplicado | ❌ `b.pdf`: ya está en tus documentos como `a.pdf`. |
| Sin texto | ❌ `a.pdf`: no se pudo leer texto del archivo. |
| Fallo | ❌ `a.pdf`: no se pudo indexar. Inténtalo de nuevo en unos momentos. |

## 6. Tema y accesibilidad
- `gr.themes.Soft()`, como hasta ahora; sigue el modo claro u oscuro del sistema.
- El resultado se distingue por el texto, no solo por el icono.
- El componente de subida se puede usar con teclado; sus textos siguen el idioma del navegador.

## 7. Trazabilidad
| Requisito | Criterios | Dónde se ve en la interfaz |
|-----------|-----------|----------------------------|
| RF-01 | CA-01, CA-12 | `gr.File` múltiple |
| RF-02, RF-08 | CA-01, CA-11 | Líneas ✅ |
| RF-03 | CA-03, CA-04 | Sin elemento visual |
| RF-04 | CA-02 | Fuentes en el chat |
| RF-05, RF-07 | CA-05 a CA-07, CA-09, CA-10 | Líneas ❌ |
| RF-06 | CA-06, CA-08 | Ayuda del panel y mensaje de tamaño |
| RF-09 | CA-12 | Una línea por archivo |
| RF-10 | CA-13 | Línea "no se pudo indexar" |

## Verificación de la maqueta
Comprobado en el navegador (modo oscuro): vacío, indexado con sufijo, formato rechazado, nombres con tildes, `ñ`, paréntesis, `#` y `&` sin alterar, y móvil con el panel abierto y cerrado. No comprobado: subida múltiple (la herramienta carga un archivo cada vez), el resto de los rechazos, el indicador de carga y el modo claro.
