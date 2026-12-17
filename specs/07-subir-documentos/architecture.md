# Arquitectura: Subir documentos desde la web

- **Especificación:** [spec.md](spec.md)
- **Estado:** Aprobado

## 1. Arquitectura actual
Comprobado en el código:
- `app.py` valida la configuración, llama a `sync_index()` una vez y lanza `build_ui(motor)`.
- `index.py`: `sync_index()` carga todo `data/`, embebe solo los chunks nuevos y **borra los vectores de lo que no esté en `data/`**. Por eso lo subido debe guardarse en `data/`.
- Los identificadores de chunk dependen del modelo, la ruta relativa a `data/`, la página y el texto (`chunk_ids`).
- `documents.py`: `_load_file()` lee un archivo y devuelve `[]` con un aviso si no es soportado o legible.
- `ui.py`: `build_ui()` devuelve un `gr.ChatInterface`; las pruebas usan sus atributos (`validator`, `chatbot`, `_submit_fn`).
- `engine.py` consulta el índice en cada pregunta.

Supuesto a verificar al implementar: un vector añadido por otro cliente de Chroma sobre la misma carpeta, en el mismo proceso, es visible para el índice que ya usa el motor (CA-02 lo prueba).

## 2. Arquitectura propuesta
```mermaid
flowchart LR
    UI[ui.py: gr.File] -->|rutas temporales| U[uploads.py]
    U -->|validar y copiar| D[(data/)]
    U -->|add_file| I[index.py]
    I --> L[documents.py] --> C[chunking.py] --> E[embeddings.py]
    I --> DB[(chroma_db/)]
    M[engine.py] --> DB
```

- **`uploads.py` (nuevo):** reglas de subida, sin Gradio. Valida nombre, formato y tamaño; detecta duplicados por SHA-256; elige el nombre con sufijo; copia a `data/`; indexa; si algo falla, borra la copia. Devuelve un resultado por archivo y nunca lanza por un archivo concreto.
- **`index.py`:** nueva función `add_file(path, data_dir, index_dir, embed_model, chunking)` que carga, divide, embebe y añade por lotes solo ese archivo, con los mismos identificadores que `sync_index`. Antes borra los vectores antiguos de esa misma ruta (de un archivo borrado a mano); si falla a mitad, borra lo que añadió.
- **`ui.py`:** `build_ui(ask, subir=None)` añade la subida dentro del `ChatInterface`; recibe la función de subida, igual que recibe el motor.
- **`app.py`:** conecta `uploads` con las carpetas y el límite.

## 3. Cambios necesarios
| Archivo o módulo | Cambio | Requisitos |
|------------------|--------|------------|
| `src/webagent/config.py` | `load_upload_config()` con `MAX_UPLOAD_MB` | RF-06 |
| `src/webagent/documents.py` | Hacer pública la lectura de un archivo y el listado de archivos visibles | RF-05, RF-07 |
| `src/webagent/index.py` | `add_file()`; extraer la apertura de la colección y la asignación de ids | RF-03, RF-10 |
| `src/webagent/uploads.py` | Nuevo | RF-02, RF-05, RF-07 a RF-10 |
| `src/webagent/ui.py` | Componente de subida y mensajes de resultado | RF-01, RF-02, RF-09 |
| `app.py` | Validar el límite antes de indexar y conectar la subida | RF-04, RF-06 |
| `tests/test_uploads.py` (nuevo), `test_index.py`, `test_config.py`, `test_ui_app.py`, `test_app.py` | Pruebas; el `build_ui` falso de `test_app.py` acepta el nuevo parámetro | Todos |
| `.env.example`, `README.md` | Documentar | RF-06 |

## 4. Datos e integraciones
Sin cambios de esquema en Chroma. Gradio deja el archivo en una carpeta temporal; la app lo copia a `data/`.

## 5. Decisiones
| Decisión | Alternativas | Motivo |
|----------|--------------|--------|
| Indexar solo el archivo subido (`add_file`) | Volver a llamar a `sync_index()` | `sync_index` relee todo `data/` y también embebería o borraría cambios hechos a mano; incumpliría RF-03 |
| Copiar a `data/` y deshacer si falla | Indexar desde el temporal y mover después | Los ids y las fuentes dependen de la ruta dentro de `data/` |
| Lógica en `uploads.py` | Ponerla en `ui.py` | Se prueba sin Gradio y `ui.py` sigue dependiendo solo de funciones |
| Añadir la subida dentro del `ChatInterface` | Envolverlo en `gr.Blocks` con pestañas | No rompe las pruebas ni el `api_name="chat"`; la disposición exacta la fija el diseño |
| Validar formato y tamaño en el servidor | `file_types` y `max_file_size` de Gradio | Mensajes en español y por archivo |

## 6. Riesgos
- Si `add_file` calculara ids distintos a los de `sync_index`, se pagaría de nuevo al reiniciar: lo cubre CA-04.
- Un archivo de 10 MB de texto puede tardar y costar: queda acotado por `MAX_UPLOAD_MB`.
- Cerrar la app a mitad de una subida deja el archivo en `data/`: el arranque siguiente lo completa.
- Dos pestañas subiendo a la vez: la subida se procesa de una en una.

## 7. Plan de implementación
1. Configuración del límite (CA-08).
2. `add_file` en el índice (CA-03, CA-04).
3. `uploads.py` (CA-05 a CA-07, CA-09 a CA-13).
4. Interfaz y `app.py` (CA-01, CA-02, CA-12).
5. README y `.env.example`.
