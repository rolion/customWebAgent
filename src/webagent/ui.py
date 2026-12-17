"""Interfaz de chat. Depende solo del contrato `ask(pregunta, turnos) -> {respuesta, fuentes}`.

`turnos` son las preguntas y respuestas que se ven en pantalla: el motor no guarda otra memoria.
"""

import logging
import re
from collections.abc import Callable

import gradio as gr

from src.webagent.language import SPANISH, add_marker, chosen_language, messages_for

logger = logging.getLogger(__name__)

LIMITE_CARACTERES = 2000
# En español, el idioma sin elección; los demás están en `language.py`.
MENSAJE_PREGUNTA_VACIA = SPANISH.empty_question
MENSAJE_PREGUNTA_LARGA = SPANISH.long_question.format(limit=LIMITE_CARACTERES)
MENSAJE_ERROR = SPANISH.error

TEXTO_DE_AYUDA = "Escribe tu pregunta…"

Turnos = list[tuple[str, str]]
# Con un idioma elegido recibe además su código como tercer argumento.
Motor = Callable[..., dict]


def responder(
    pregunta: str | None, ask: Motor, turnos: Turnos = (), idioma: str | None = None
) -> str | list[str]:
    """Devuelve un aviso, o dos mensajes: la respuesta y sus fuentes.

    Van separados para que un Markdown o HTML a medias en la respuesta no las deforme.
    """
    pregunta = (pregunta or "").strip()
    problema = _problema_de_la_pregunta(pregunta, idioma)
    if problema:
        return problema

    try:
        extra = (idioma,) if idioma else ()
        respuesta, fuentes = _leer_resultado(ask(pregunta, list(turnos), *extra))
    except KeyboardInterrupt:
        raise
    # BaseException: un índice dañado puede llegar como PanicException de Chroma.
    except BaseException as error:
        # Cualquier fallo del motor se oculta al usuario para que la app siga en pie.
        # Solo el tipo: el mensaje y la traza pueden traer la API key o texto de documentos.
        logger.error("El motor no pudo responder (%s)", type(error).__name__)
        return messages_for(idioma).error

    return [respuesta, _formatear_fuentes(fuentes, idioma)]


def turnos_visibles(historial: list[dict]) -> Turnos:
    """Las preguntas respondidas. Un error o un aviso ocupan un solo mensaje y no cuentan."""
    grupos: list[list[str]] = []
    for mensaje in historial:
        if mensaje["role"] == "user":
            grupos.append([])
        if grupos:
            grupos[-1].append(_texto(mensaje["content"]))
    return [(grupo[0].strip(), grupo[1]) for grupo in grupos if len(grupo) == 3]


def _texto(contenido: str | list[dict]) -> str:
    if isinstance(contenido, str):
        return contenido
    return "".join(bloque.get("text", "") for bloque in contenido)


def _problema_de_la_pregunta(pregunta: str, idioma: str | None) -> str | None:
    if not pregunta:
        return messages_for(idioma).empty_question
    if len(pregunta) > LIMITE_CARACTERES:
        return messages_for(idioma).long_question.format(limit=LIMITE_CARACTERES)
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


def _formatear_fuentes(fuentes: list[str], idioma: str | None) -> str:
    nombres = (" ".join(fuente.splitlines()).strip() for fuente in fuentes)
    unicas = dict.fromkeys(nombre for nombre in nombres if nombre)
    if not unicas:
        return messages_for(idioma).no_sources
    return f"**{messages_for(idioma).sources}:**\n" + "\n".join(f"- {_literal(fuente)}" for fuente in unicas)


def _literal(texto: str) -> str:
    """Como código en línea, Markdown y HTML no interpretan nada del nombre."""
    comillas_seguidas = re.findall("`+", texto)
    delimitador = "`" * (max(map(len, comillas_seguidas), default=0) + 1)
    margen = " " if texto.startswith("`") or texto.endswith("`") else ""
    return f"{delimitador}{margen}{texto}{margen}{delimitador}"


def build_ui(ask: Motor) -> gr.ChatInterface:
    def chat(pregunta: str, historial: list[dict], request: gr.Request = None):
        return responder(pregunta, ask, turnos_visibles(historial), chosen_language(request))

    interfaz = gr.ChatInterface(
        fn=chat,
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
            placeholder=TEXTO_DE_AYUDA,
            submit_btn=True,
            scale=7,
        ),
        validator=_validar_en_formulario,
        api_name="chat",
        analytics_enabled=False,
    )
    _reponer_texto_de_ayuda(interfaz)
    with interfaz:
        add_marker()
    return interfaz


def _reponer_texto_de_ayuda(interfaz: gr.ChatInterface) -> None:
    """ChatInterface vacía el texto de ayuda al enviar y no lo repone."""
    with interfaz:
        interfaz.chatbot.change(
            lambda: gr.update(placeholder=TEXTO_DE_AYUDA),
            outputs=interfaz.textbox,
            queue=False,
            api_visibility="private",
        )


def _validar_en_formulario(pregunta: str, request: gr.Request = None) -> dict:
    problema = _problema_de_la_pregunta((pregunta or "").strip(), chosen_language(request))
    return gr.validate(problema is None, problema or "")
