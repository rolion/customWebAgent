"""Maqueta de la subida de documentos: datos falsos, sin guardar ni indexar nada.

Ejecutar: python specs/07-subir-documentos/ui_mock.py
El resultado de cada archivo depende de su nombre: otra extensión se rechaza y un
nombre con "duplicado", "grande", "vacio", "copia" o "falla" muestra ese estado.
"""

import time
from pathlib import Path

import gradio as gr

EXTENSIONES = {".pdf", ".txt", ".docx", ".csv"}


def resultado_de(nombre):
    base, extension = Path(nombre).stem, Path(nombre).suffix.lower()
    if extension not in EXTENSIONES:
        return f"❌ `{nombre}`: formato no soportado. Usa PDF, TXT, DOCX o CSV."
    if "grande" in base:
        return f"❌ `{nombre}`: supera el límite de 10 MB."
    if "duplicado" in base:
        return f"❌ `{nombre}`: ya está en tus documentos como `informe.pdf`."
    if "vacio" in base:
        return f"❌ `{nombre}`: no se pudo leer texto del archivo."
    if "falla" in base:
        return f"❌ `{nombre}`: no se pudo indexar. Inténtalo de nuevo en unos momentos."
    if "copia" in base:
        return (
            f"✅ `{nombre}`: indexado como `{base} (2){extension}`, "
            "porque ya había otro archivo con ese nombre."
        )
    return f"✅ `{nombre}`: indexado."


def subir(rutas):
    time.sleep(2)
    lineas = [f"- {resultado_de(Path(ruta).name)}" for ruta in rutas or []]
    # Vaciar el componente permite volver a elegir el mismo archivo.
    return None, "\n".join(lineas)


def responder(mensaje, historial):
    return "Esta es una respuesta de ejemplo.\n\n**Fuentes:**\n- informe.pdf"


demo = gr.ChatInterface(
    fn=responder,
    title="Custom Web Agent",
    chatbot=gr.Chatbot(
        show_label=False,
        placeholder="Haz una pregunta sobre tus documentos.",
        buttons=["copy"],
        feedback_options=None,
        scale=1,
    ),
    textbox=gr.Textbox(
        show_label=False,
        label="Pregunta",
        placeholder="Escribe tu pregunta…",
        submit_btn=True,
        scale=7,
    ),
)

with demo, gr.Sidebar(label="Documentos"):
    gr.Markdown("### Documentos\nPDF, TXT, DOCX o CSV, hasta 10 MB cada uno.")
    archivos = gr.File(label="Subir documentos", file_count="multiple", height=180)
    resultados = gr.Markdown()
    archivos.upload(
        subir,
        inputs=archivos,
        outputs=[archivos, resultados],
        show_progress_on=resultados,
        api_visibility="private",
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", share=False, theme=gr.themes.Soft())
