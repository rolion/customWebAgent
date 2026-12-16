"""Interfaz de chat. Depende solo del contrato `ask(pregunta) -> {respuesta, fuentes}`."""

import logging
import re
from collections.abc import Callable

import gradio as gr

logger = logging.getLogger(__name__)

LIMITE_CARACTERES = 2000
MENSAJE_PREGUNTA_VACIA = "Escribe una pregunta."
MENSAJE_PREGUNTA_LARGA = f"La pregunta supera los {LIMITE_CARACTERES} caracteres."
MENSAJE_ERROR = "No pude responder tu pregunta. Inténtalo de nuevo en unos momentos."

Motor = Callable[[str], dict]

_CARACTERES_MARKDOWN = re.compile(r"([\\`*_\[\]()#~|])")


def responder(pregunta: str, ask: Motor) -> str:
    pregunta = pregunta.strip()
    problema = _problema_de_la_pregunta(pregunta)
    if problema:
        return problema

    try:
        respuesta, fuentes = _leer_resultado(ask(pregunta))
    except Exception:
        # Cualquier fallo del motor se oculta al usuario para que la app siga en pie.
        logger.exception("El motor no pudo responder")
        return MENSAJE_ERROR

    return f"{respuesta}\n\n{_formatear_fuentes(fuentes)}"


def _problema_de_la_pregunta(pregunta: str) -> str | None:
    if not pregunta:
        return MENSAJE_PREGUNTA_VACIA
    if len(pregunta) > LIMITE_CARACTERES:
        return MENSAJE_PREGUNTA_LARGA
    return None


def _leer_resultado(resultado: object) -> tuple[str, list[str]]:
    if not isinstance(resultado, dict):
        raise ValueError(f"El motor no devolvió un diccionario: {type(resultado).__name__}")

    respuesta = resultado.get("respuesta")
    fuentes = resultado.get("fuentes")
    if not isinstance(respuesta, str) or not respuesta.strip():
        raise ValueError("El motor devolvió una 'respuesta' vacía o que no es texto")
    if not isinstance(fuentes, list) or not all(isinstance(f, str) for f in fuentes):
        raise ValueError("El motor devolvió unas 'fuentes' que no son una lista de textos")

    return respuesta, fuentes


def _formatear_fuentes(fuentes: list[str]) -> str:
    unicas = dict.fromkeys(fuente for fuente in fuentes if fuente.strip())
    if not unicas:
        return "Sin fuentes"
    return "**Fuentes:**\n" + "\n".join(f"- {_literal(fuente)}" for fuente in unicas)


def _literal(texto: str) -> str:
    """Escapa Markdown y HTML para que el nombre se vea tal cual."""
    sin_html = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return _CARACTERES_MARKDOWN.sub(r"\\\1", sin_html)


def build_ui(ask: Motor) -> gr.ChatInterface:
    return gr.ChatInterface(
        fn=lambda pregunta, _historial: responder(pregunta, ask),
        title="Custom Web Agent",
        chatbot=gr.Chatbot(
            show_label=False,
            placeholder="Haz una pregunta sobre tus documentos.",
            buttons=["copy"],
            feedback_options=None,
            scale=1,
        ),
        textbox=gr.Textbox(
            label="Pregunta",
            show_label=False,
            placeholder="Escribe tu pregunta…",
            submit_btn=True,
            scale=7,
        ),
        validator=_validar_en_formulario,
        api_name="chat",
    )


def _validar_en_formulario(pregunta: str) -> dict:
    problema = _problema_de_la_pregunta(pregunta.strip())
    return gr.validate(problema is None, problema or "")
