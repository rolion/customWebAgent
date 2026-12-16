"""La interfaz completa, con la app servida en un puerto local y sin API key."""

import asyncio

import gradio as gr
import pytest
from gradio_client import Client

from src.webagent.fake_engine import ask as motor_falso
from src.webagent.ui import (
    LIMITE_CARACTERES,
    MENSAJE_ERROR,
    MENSAJE_PREGUNTA_LARGA,
    MENSAJE_PREGUNTA_VACIA,
    TEXTO_DE_AYUDA,
    build_ui,
)


class MotorEspia:
    def __init__(self):
        self.preguntas = []
        self.turnos = []

    def __call__(self, pregunta, turnos):
        self.preguntas.append(pregunta)
        self.turnos.append(turnos)
        return motor_falso(pregunta, turnos)


@pytest.fixture(scope="module")
def motor():
    return MotorEspia()


@pytest.fixture(scope="module")
def cliente(motor):
    demo = build_ui(motor)
    demo.launch(server_name="127.0.0.1", share=False, prevent_thread_lock=True)
    yield Client(demo.local_url, verbose=False)
    demo.close()


def preguntar(cliente, texto):
    return cliente.predict(texto, api_name="/chat")


def test_una_pregunta_muestra_la_respuesta_con_sus_fuentes(cliente):
    respuesta = preguntar(cliente, "¿Qué dice el manual?")

    assert respuesta[1] == "**Fuentes:**\n- `manual.pdf`\n- `notas.txt`"


def test_sinfuentes_lo_avisa(cliente):
    assert preguntar(cliente, "/sinfuentes")[1] == "Sin fuentes"


def test_los_errores_repetidos_no_dejan_la_app_inservible(cliente):
    assert preguntar(cliente, "/error") == MENSAJE_ERROR
    assert preguntar(cliente, "/error") == MENSAJE_ERROR
    assert "Fuentes" in preguntar(cliente, "otra pregunta")[1]


@pytest.mark.parametrize(
    "texto, aviso",
    [
        ("   ", MENSAJE_PREGUNTA_VACIA),
        ("a" * (LIMITE_CARACTERES + 1), MENSAJE_PREGUNTA_LARGA),
        ("a" * 100_000, MENSAJE_PREGUNTA_LARGA),
    ],
    ids=["en blanco", "2001 caracteres", "enorme"],
)
def test_la_api_no_envia_al_motor_una_pregunta_invalida(cliente, motor, texto, aviso):
    llamadas = len(motor.preguntas)

    assert preguntar(cliente, texto) == aviso
    assert len(motor.preguntas) == llamadas


@pytest.mark.parametrize(
    "texto, aviso",
    [
        ("", MENSAJE_PREGUNTA_VACIA),
        (" \n\t ", MENSAJE_PREGUNTA_VACIA),
        ("a" * (LIMITE_CARACTERES + 1), MENSAJE_PREGUNTA_LARGA),
    ],
    ids=["vacía", "espacios", "larga"],
)
def test_el_formulario_rechaza_la_pregunta_con_un_aviso(texto, aviso):
    validacion = build_ui(motor_falso).validator(texto)

    assert validacion["is_valid"] is False
    assert validacion["message"] == aviso


def test_el_formulario_admite_una_pregunta_en_el_limite():
    assert build_ui(motor_falso).validator("a" * LIMITE_CARACTERES)["is_valid"] is True


def test_el_historial_acumula_los_turnos_en_orden():
    demo = build_ui(motor_falso)
    preguntas = ["primera", "/sinfuentes", "/error", "primera"]
    historial = []

    for pregunta in preguntas:
        _, historial = asyncio.run(demo._submit_fn(pregunta, historial))

    def textos(rol):
        return [str(m["content"]) for m in historial if m["role"] == rol]

    # El error es un solo mensaje; cada respuesta correcta, dos (texto y fuentes).
    assert len(historial) == 2 * len(preguntas) + 3
    assert all(p in texto for p, texto in zip(preguntas, textos("user")))
    respuestas = textos("assistant")
    assert len(respuestas) == 7
    assert "manual.pdf" in respuestas[1]
    assert "Sin fuentes" in respuestas[3]
    assert MENSAJE_ERROR in respuestas[4]
    assert "manual.pdf" in respuestas[6]


def test_un_motor_fuera_de_contrato_no_impide_la_siguiente_pregunta():
    resultados = iter([None, {"respuesta": "Bien", "fuentes": []}])
    demo = build_ui(lambda *_: next(resultados))

    primera, _ = asyncio.run(demo._submit_fn("uno", []))
    segunda, _ = asyncio.run(demo._submit_fn("dos", []))

    assert primera == MENSAJE_ERROR
    assert segunda == ["Bien", "Sin fuentes"]


def test_la_interfaz_no_envia_telemetria_a_gradio(monkeypatch):
    monkeypatch.delenv("GRADIO_ANALYTICS_ENABLED")

    assert build_ui(motor_falso).analytics_enabled is False


def test_el_texto_de_ayuda_se_repone_cuando_cambia_la_conversacion():
    demo = build_ui(motor_falso)
    al_cambiar = (demo.chatbot._id, "change")

    reposiciones = [f.fn() for f in demo.fns.values() if al_cambiar in f.targets and not f.inputs]

    assert gr.update(placeholder=TEXTO_DE_AYUDA) in reposiciones


def enviar(demo, pregunta, historial):
    return asyncio.run(demo._submit_fn(pregunta, historial))[1]


def test_el_motor_recibe_los_turnos_anteriores_por_http():
    motor = MotorEspia()
    demo = build_ui(motor)
    demo.launch(server_name="127.0.0.1", share=False, prevent_thread_lock=True)
    try:
        cliente = Client(demo.local_url, verbose=False)
        preguntar(cliente, "primera")
        preguntar(cliente, "/error")
        preguntar(cliente, "segunda")
    finally:
        demo.close()

    assert motor.turnos[-1] == [("primera", "Esta es una respuesta de ejemplo.")]


def test_deshacer_quita_el_turno_de_la_memoria():
    # Reintentar recorta el historial con la misma función de Gradio que deshacer.
    motor = MotorEspia()
    demo = build_ui(motor)
    historial = enviar(demo, "segunda", enviar(demo, "primera", []))

    # Gradio recorta los mensajes tal como los muestra el chat.
    mostrados = demo.chatbot.preprocess(demo.chatbot.postprocess(historial))
    recortado, _ = demo._pop_last_user_message(mostrados)
    enviar(demo, "otra", recortado)

    assert [pregunta for pregunta, _ in motor.turnos[-1]] == ["primera"]


def test_cada_pestana_tiene_su_propia_memoria():
    motor = MotorEspia()
    demo = build_ui(motor)
    demo.launch(server_name="127.0.0.1", share=False, prevent_thread_lock=True)
    try:
        una, otra = (Client(demo.local_url, verbose=False) for _ in range(2))
        preguntar(una, "primera")
        preguntar(otra, "en otra pestaña")
    finally:
        demo.close()

    assert motor.turnos[-1] == []
