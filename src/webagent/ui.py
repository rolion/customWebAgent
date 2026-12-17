"""Interfaz de chat y subida de documentos.

El chat depende solo del contrato `ask(pregunta, turnos) -> {respuesta, fuentes}`.

`turnos` son las preguntas y respuestas que se ven en pantalla: el motor no guarda otra memoria.
"""

import logging
import re
from collections.abc import Callable

import gradio as gr

from src.webagent.config import DEFAULT_MAX_UPLOAD_MB
from src.webagent.interface_texts import SPANISH_TEXTS, texts_for
from src.webagent.language import (
    SPANISH,
    add_marker,
    add_translation_trigger,
    chosen_language,
    messages_for,
)
from src.webagent.uploads import Status, UploadResult

logger = logging.getLogger(__name__)

LIMITE_CARACTERES = 2000
# En español, el idioma sin elección; los demás están en `language.py`.
MENSAJE_PREGUNTA_VACIA = SPANISH.empty_question
MENSAJE_PREGUNTA_LARGA = SPANISH.long_question.format(limit=LIMITE_CARACTERES)
MENSAJE_ERROR = SPANISH.error

TEXTO_DE_AYUDA = SPANISH_TEXTS.question_placeholder
_CLASE_RESULTADOS = "resultados-de-subida"
# Un nombre largo sin espacios no cabe en el panel si no se puede partir.
ESTILOS = f".{_CLASE_RESULTADOS}, .{_CLASE_RESULTADOS} * {{ overflow-wrap: anywhere; }}"

Turnos = list[tuple[str, str]]
# Con un idioma elegido recibe además su código como tercer argumento.
Motor = Callable[..., dict]
Subida = Callable[[list[str]], list[UploadResult]]

MENSAJE_ERROR_DE_SUBIDA = SPANISH_TEXTS.upload_error
# Cada motivo es un campo de `InterfaceTexts`.
_RECHAZOS = {
    Status.INVALID_NAME: "invalid_name",
    Status.UNSUPPORTED: "unsupported",
    Status.TOO_LARGE: "too_large",
    Status.DUPLICATE: "duplicate",
    Status.NO_TEXT: "no_text",
    Status.FAILED: "failed",
}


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
    nombres = (_en_una_linea(fuente) for fuente in fuentes)
    unicas = dict.fromkeys(nombre for nombre in nombres if nombre)
    if not unicas:
        return messages_for(idioma).no_sources
    lista = "\n".join(f"- {_literal(fuente)}" for fuente in unicas)
    return f"**{messages_for(idioma).sources}:**\n{lista}"


def _literal(texto: str) -> str:
    """Como código en línea, Markdown y HTML no interpretan nada del nombre."""
    comillas_seguidas = re.findall("`+", texto)
    delimitador = "`" * (max(map(len, comillas_seguidas), default=0) + 1)
    margen = " " if texto.startswith("`") or texto.endswith("`") else ""
    return f"{delimitador}{margen}{texto}{margen}{delimitador}"


def subir_archivos(
    rutas: list[str] | None, subir: Subida, limite_mb: int, idioma: str | None = None
) -> tuple[None, str]:
    """Devuelve el componente vacío, para poder repetir archivo, y una línea por resultado."""
    if not rutas:
        return None, ""
    try:
        resultados = subir(rutas)
    except Exception as error:
        logger.error("La subida falló (%s)", type(error).__name__)
        return None, texts_for(idioma).upload_error
    lineas = (_linea(resultado, limite_mb, idioma) for resultado in resultados)
    return None, "\n".join(f"- {linea}" for linea in lineas)


def _linea(resultado: UploadResult, limite_mb: int, idioma: str | None) -> str:
    textos = texts_for(idioma)
    nombre = _literal(_en_una_linea(resultado.name))
    if resultado.status is Status.INDEXED:
        if resultado.stored_as == resultado.name:
            return f"✅ {nombre}: {textos.indexed}"
        guardado = textos.indexed_as.format(stored_as=_literal(resultado.stored_as))
        return f"✅ {nombre}: {guardado}"
    existente = _literal(_en_una_linea(resultado.duplicate_of or ""))
    motivo = getattr(textos, _RECHAZOS[resultado.status])
    return f"❌ {nombre}: {motivo.format(limit_mb=limite_mb, existing=existente)}"


def _en_una_linea(texto: str) -> str:
    return " ".join(texto.splitlines()).strip()


def build_ui(
    ask: Motor, subir: Subida | None = None, limite_mb: int = DEFAULT_MAX_UPLOAD_MB
) -> gr.ChatInterface:
    def chat(pregunta: str, historial: list[dict], request: gr.Request = None):
        return responder(pregunta, ask, turnos_visibles(historial), chosen_language(request))

    interfaz = gr.ChatInterface(
        fn=chat,
        title="Custom Web Agent",
        chatbot=gr.Chatbot(
            show_label=False,
            placeholder=SPANISH_TEXTS.chat_placeholder,
            buttons=["copy"],
            feedback_options=None,
            scale=1,
        ),
        textbox=gr.Textbox(
            label=SPANISH_TEXTS.question_label,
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
    panel = _anadir_panel_de_subida(interfaz, subir, limite_mb) if subir else []
    _traducir_al_elegir_idioma(interfaz, panel, limite_mb)
    with interfaz:
        add_marker()
    return interfaz


def _anadir_panel_de_subida(
    interfaz: gr.ChatInterface, subir: Subida, limite_mb: int
) -> list[gr.components.Component | gr.Sidebar]:
    """Devuelve los componentes con textos que traducir: el panel, su ayuda y la subida."""
    with interfaz, gr.Sidebar(label=SPANISH_TEXTS.documents) as panel:
        ayuda = gr.Markdown(_ayuda_del_panel(None, limite_mb))
        archivos = gr.File(label=SPANISH_TEXTS.upload_label, file_count="multiple", height=180)
        resultados = gr.Markdown(elem_classes=_CLASE_RESULTADOS)

        def al_subir(rutas: list[str] | None, request: gr.Request = None):
            return subir_archivos(rutas, subir, limite_mb, chosen_language(request))

        archivos.upload(
            al_subir,
            inputs=archivos,
            outputs=[archivos, resultados],
            show_progress_on=resultados,
            api_visibility="private",
        )
    return [panel, ayuda, archivos]


def _ayuda_del_panel(idioma: str | None, limite_mb: int) -> str:
    textos = texts_for(idioma)
    return f"### {textos.documents}\n{textos.documents_help.format(limit_mb=limite_mb)}"


def _traducir_al_elegir_idioma(interfaz: gr.ChatInterface, panel: list, limite_mb: int) -> None:
    """Los textos fijos ya están pintados: se cambian cuando la persona elige idioma."""

    def traducir(request: gr.Request = None) -> list[dict]:
        idioma = chosen_language(request)
        textos = texts_for(idioma)
        cambios = [
            gr.update(placeholder=textos.chat_placeholder),
            gr.update(label=textos.question_label, placeholder=textos.question_placeholder),
        ]
        if panel:
            cambios += [
                gr.update(label=textos.documents),
                gr.update(value=_ayuda_del_panel(idioma, limite_mb)),
                gr.update(label=textos.upload_label),
            ]
        return cambios

    with interfaz:
        add_translation_trigger(traducir, [interfaz.chatbot, interfaz.textbox, *panel])


def _reponer_texto_de_ayuda(interfaz: gr.ChatInterface) -> None:
    """ChatInterface vacía el texto de ayuda al enviar y no lo repone."""

    def reponer(request: gr.Request = None) -> dict:
        textos = texts_for(chosen_language(request))
        return gr.update(placeholder=textos.question_placeholder)

    with interfaz:
        interfaz.chatbot.change(
            reponer, outputs=interfaz.textbox, queue=False, api_visibility="private"
        )


def _validar_en_formulario(pregunta: str, request: gr.Request = None) -> dict:
    problema = _problema_de_la_pregunta((pregunta or "").strip(), chosen_language(request))
    return gr.validate(problema is None, problema or "")
