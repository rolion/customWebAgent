"""Interfaz de chat. Depende solo del contrato `ask(pregunta, turnos) -> {respuesta, fuentes}`.

`turnos` son las preguntas y respuestas que se ven en pantalla: el motor no guarda otra memoria.
"""

import logging
import re
from collections.abc import Callable

import gradio as gr

logger = logging.getLogger(__name__)

LIMITE_CARACTERES = 2000
MENSAJE_PREGUNTA_VACIA = "Escribe una pregunta."
MENSAJE_PREGUNTA_LARGA = f"La pregunta supera los {LIMITE_CARACTERES} caracteres."
MENSAJE_ERROR = "No pude responder tu pregunta. Inténtalo de nuevo en unos momentos."

TEXTO_DE_AYUDA = "Escribe tu pregunta…"

Turnos = list[tuple[str, str]]
Motor = Callable[[str, Turnos], dict]


def responder(pregunta: str | None, ask: Motor, turnos: Turnos = ()) -> str | list[str]:
    """Devuelve un aviso, o dos mensajes: la respuesta y sus fuentes.

    Van separados para que un Markdown o HTML a medias en la respuesta no las deforme.
    """
    pregunta = (pregunta or "").strip()
    problema = _problema_de_la_pregunta(pregunta)
    if problema:
        return problema

    try:
        respuesta, fuentes = _leer_resultado(ask(pregunta, list(turnos)))
    except KeyboardInterrupt:
        raise
    # BaseException: un índice dañado puede llegar como PanicException de Chroma.
    except BaseException as error:
        # Cualquier fallo del motor se oculta al usuario para que la app siga en pie.
        # Solo el tipo: el mensaje y la traza pueden traer la API key o texto de documentos.
        logger.error("El motor no pudo responder (%s)", type(error).__name__)
        return MENSAJE_ERROR

    return [respuesta, _formatear_fuentes(fuentes)]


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
    nombres = (" ".join(fuente.splitlines()).strip() for fuente in fuentes)
    unicas = dict.fromkeys(nombre for nombre in nombres if nombre)
    if not unicas:
        return "Sin fuentes"
    return "**Fuentes:**\n" + "\n".join(f"- {_literal(fuente)}" for fuente in unicas)


def _literal(texto: str) -> str:
    """Como código en línea, Markdown y HTML no interpretan nada del nombre."""
    comillas_seguidas = re.findall("`+", texto)
    delimitador = "`" * (max(map(len, comillas_seguidas), default=0) + 1)
    margen = " " if texto.startswith("`") or texto.endswith("`") else ""
    return f"{delimitador}{margen}{texto}{margen}{delimitador}"


def build_ui(ask: Motor) -> gr.ChatInterface:
    interfaz = gr.ChatInterface(
        fn=lambda pregunta, historial: responder(pregunta, ask, turnos_visibles(historial)),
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


def _validar_en_formulario(pregunta: str) -> dict:
    problema = _problema_de_la_pregunta((pregunta or "").strip())
    return gr.validate(problema is None, problema or "")
