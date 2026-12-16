import gradio as gr
import pytest
from gradio_client import Client

import app
from src.webagent import config
from src.webagent.config import ConfigError


class InterfazDePrueba:
    def __init__(self):
        self.lanzamientos = []

    def launch(self, **opciones):
        self.lanzamientos.append(opciones)


@pytest.fixture
def interfaces(monkeypatch):
    """Sustituye build_ui para que main() no levante un servidor."""
    creadas = []

    def build_ui_de_prueba(ask):
        creadas.append((ask, InterfazDePrueba()))
        return creadas[-1][1]

    monkeypatch.setattr(app, "build_ui", build_ui_de_prueba)
    return creadas


def test_main_sale_con_codigo_distinto_de_cero_si_falta_api_key(monkeypatch, capsys, interfaces):
    def load_config_que_falla():
        raise ConfigError("Falta OPENAI_API_KEY. Copia .env.example a .env y completa tu API key.")

    monkeypatch.setattr(app, "load_config", load_config_que_falla)

    with pytest.raises(SystemExit) as exc_info:
        app.main()

    assert exc_info.value.code != 0
    assert "OPENAI_API_KEY" in capsys.readouterr().err
    assert interfaces == []


@pytest.mark.parametrize("clave", [None, "   "])
def test_sin_api_key_real_no_se_construye_la_interfaz(monkeypatch, interfaces, clave):
    # Sin esto se leería el .env de quien ejecuta las pruebas.
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    if clave is not None:
        monkeypatch.setenv("OPENAI_API_KEY", clave)

    with pytest.raises(SystemExit):
        app.main()

    assert interfaces == []


def test_main_lanza_una_vez_la_interfaz_solo_en_local(monkeypatch, interfaces):
    monkeypatch.setattr(app, "load_config", lambda: object())

    app.main()

    [(motor, interfaz)] = interfaces
    [opciones] = interfaz.lanzamientos
    assert motor is app.ask
    assert opciones["server_name"] == "127.0.0.1"
    assert opciones["share"] is False


def test_la_app_real_ignora_las_variables_que_la_abririan(monkeypatch):
    monkeypatch.setenv("GRADIO_SHARE", "True")
    monkeypatch.setenv("GRADIO_SERVER_NAME", "0.0.0.0")
    monkeypatch.setattr(app, "load_config", lambda: object())
    monkeypatch.setattr(
        app, "ask", lambda _: {"respuesta": "Motor alternativo", "fuentes": []}
    )
    lanzadas = []
    lanzar = gr.Blocks.launch

    def lanzar_sin_bloquear(demo, **opciones):
        lanzadas.append(demo)
        return lanzar(demo, prevent_thread_lock=True, **opciones)

    monkeypatch.setattr(gr.Blocks, "launch", lanzar_sin_bloquear)

    app.main()

    [demo] = lanzadas
    try:
        assert demo.local_url.startswith("http://127.0.0.1:")
        assert demo.share_url is None
        cliente = Client(demo.local_url, verbose=False)
        assert cliente.predict("hola", api_name="/chat").startswith("Motor alternativo")
    finally:
        demo.close()
