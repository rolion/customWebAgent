"""Maqueta de la interfaz de chat: datos falsos, sin lógica real ni llamadas externas.

Ejecutar: python specs/06-interfaz-chat-gradio/ui_mock.py
Escribe /sinfuentes o /error para ver esos estados.
"""

import time

import gradio as gr

LIMITE = 2000


def responder(mensaje, historial):
    time.sleep(1)
    pregunta = mensaje.strip()
    if pregunta == "/error":
        return "No pude responder tu pregunta. Inténtalo de nuevo en unos momentos."
    if pregunta == "/sinfuentes":
        return "No lo sé: no encontré esa información en los documentos.\n\nSin fuentes"
    return (
        "Esta es una respuesta de ejemplo.\n\n"
        "**Fuentes:**\n- manual.pdf\n- notas.txt"
    )


def validar(mensaje):
    pregunta = mensaje.strip()
    if not pregunta:
        return gr.validate(False, "Escribe una pregunta.")
    return gr.validate(
        len(pregunta) <= LIMITE,
        f"La pregunta supera los {LIMITE} caracteres.",
    )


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
    validator=validar,
)

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", share=False, theme=gr.themes.Soft())
