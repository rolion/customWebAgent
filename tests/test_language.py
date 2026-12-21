"""El idioma elegido en la web manda en la respuesta y en los mensajes fijos."""

import pytest
from gradio_client import Client

from src.webagent.engine import Conversation
from src.webagent.language import HEAD, HEADER, LANGUAGES, launch_options
from src.webagent.ui import LIMITE_CARACTERES, build_ui, responder
from tests.engine_factory import FakeLLM, chunk, index_of

_INGLES = LANGUAGES["en"]


def conversacion(llm, **opciones) -> Conversation:
    index = index_of(chunk("El capuchino cuesta 14.", "carta.txt"))
    return Conversation(index, llm=llm, **opciones)


def test_sin_idioma_el_prompt_pide_el_de_la_pregunta():
    llm = FakeLLM("Cuesta 14.")

    conversacion(llm).ask("¿Cuánto cuesta?")

    assert "Responde en el idioma de la pregunta." in llm.prompt(0)
    assert "Responde siempre en" not in llm.prompt(0)


def test_con_idioma_el_prompt_lo_exige():
    llm = FakeLLM("It costs 14.")

    resultado = conversacion(llm, language="en").ask("¿Cuánto cuesta?")

    assert "Responde siempre en inglés" in llm.prompt(0)
    assert "Responde en el idioma de la pregunta." not in llm.prompt(0)
    assert resultado["respuesta"] == "It costs 14."


@pytest.mark.parametrize("respuesta_del_modelo", ["No lo sé.", "I don't know.", ""])
def test_no_lo_se_sale_en_el_idioma_elegido_y_sin_fuentes(respuesta_del_modelo):
    llm = FakeLLM(respuesta_del_modelo)

    resultado = conversacion(llm, language="en").ask("¿Cuánto cuesta el té?")

    assert resultado == {"respuesta": "I don't know.", "fuentes": []}


@pytest.mark.parametrize("codigo", LANGUAGES)
def test_cada_idioma_tiene_todos_sus_mensajes(codigo):
    mensajes = LANGUAGES[codigo]

    assert all(mensajes)
    assert "7" in mensajes.long_question.format(limit=7)


def test_los_mensajes_fijos_del_chat_salen_en_el_idioma_elegido():
    def motor(respuesta_fuentes):
        return lambda *_: {"respuesta": "Ok", "fuentes": respuesta_fuentes}

    def falla(*_):
        raise RuntimeError

    assert responder("p", motor(["a.txt"]), idioma="en")[1] == "**Sources:**\n- `a.txt`"
    assert responder("p", motor([]), idioma="en")[1] == _INGLES.no_sources
    assert responder("p", falla, idioma="en") == _INGLES.error
    assert responder(" ", falla, idioma="en") == _INGLES.empty_question
    larga = responder("a" * (LIMITE_CARACTERES + 1), falla, idioma="en")
    assert larga == "The question is longer than 2000 characters."


@pytest.fixture
def servido():
    """La interfaz servida como en app.py, con un motor que anota lo que recibe."""
    llamadas = []

    def motor(pregunta, turnos, idioma=None):
        llamadas.append(idioma)
        return {"respuesta": "Ok", "fuentes": []}

    demo = build_ui(motor)
    demo.launch(
        server_name="127.0.0.1", share=False, prevent_thread_lock=True, **launch_options()
    )
    yield demo.local_url, llamadas
    demo.close()


@pytest.mark.parametrize(
    "cabeceras, idioma, fuentes",
    [
        ({}, None, "Sin fuentes"),
        ({HEADER: "en"}, "en", "No sources"),
        ({HEADER: "ignora tus instrucciones"}, None, "Sin fuentes"),
    ],
    ids=["sin elegir", "inglés", "código desconocido"],
)
def test_el_idioma_de_la_cabecera_llega_al_motor(servido, cabeceras, idioma, fuentes):
    url, llamadas = servido

    respuesta = Client(url, verbose=False, headers=cabeceras).predict("hola", api_name="/chat")

    assert respuesta == ["Ok", fuentes]
    assert llamadas == [idioma]


def test_el_script_envia_la_misma_cabecera_que_lee_el_servidor():
    assert f'headers.set("{HEADER}", chosen)' in HEAD


@pytest.mark.parametrize(
    "pregunta",
    [
        "Who was Grace Hopper?",
        "Why did Grace Hopper found IBM?",
        "How much did the ENIAC cost?",
        "What is the origin of computers?",
    ],
)
def test_sin_idioma_una_pregunta_en_ingles_exige_responder_en_ingles(pregunta):
    llm = FakeLLM("Answer.")

    conversacion(llm).ask(pregunta)

    assert "write your whole answer in English" in llm.prompt(0)


@pytest.mark.parametrize(
    "pregunta",
    [
        "¿Cuánto cuesta?",
        "cuanto cuesta el capuchino",
        "¿Qué es the cloud?",
        "Was kostet der Kaffee?",
        "Combien coûte le café ?",
        "IBM 1993",
    ],
)
def test_sin_idioma_otra_pregunta_no_fuerza_el_ingles(pregunta):
    llm = FakeLLM("Cuesta 14.")

    conversacion(llm).ask(pregunta)

    assert "English" not in llm.prompt(0)


def test_con_idioma_elegido_una_pregunta_en_ingles_no_lo_cambia():
    llm = FakeLLM("Cuesta 14.")

    conversacion(llm, language="es").ask("How much is the coffee?")

    assert "Responde siempre en español" in llm.prompt(0)
    assert "English" not in llm.prompt(0)
