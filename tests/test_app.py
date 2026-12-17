from functools import partial

import gradio as gr
import httpx
import openai
import pytest
from gradio_client import Client

import app
from src.webagent import config
from src.webagent.config import ConfigError
from src.webagent.index import SyncResult, add_file
from src.webagent.index import sync_index as app_sync
from src.webagent.ui import build_ui
from tests.document_factory import write_pdf
from tests.engine_factory import FakeLLM, chunk, index_of
from tests.index_factory import CHUNKING, FakeEmbedding, run_python, text_about, write

_SECRET = "sk-clave-falsa-123456"


class InterfazDePrueba:
    def __init__(self):
        self.lanzamientos = []

    def launch(self, **opciones):
        self.lanzamientos.append(opciones)


def indexed():
    return SyncResult(index=None, added=0, reused=0, removed=0)


@pytest.fixture
def interfaces(monkeypatch):
    """Sustituye build_ui para que main() no levante un servidor."""
    creadas = []

    def build_ui_de_prueba(ask, subir, limite_mb):
        creadas.append((ask, InterfazDePrueba()))
        return creadas[-1][1]

    monkeypatch.setattr(app, "build_ui", build_ui_de_prueba)
    return creadas


@pytest.fixture(autouse=True)
def sin_efectos_reales(monkeypatch, interfaces):
    """Ninguna prueba indexa `data/`, toca el `chroma_db/` del proyecto ni levanta el chat."""

    def not_replaced():
        raise AssertionError("la prueba debe sustituir app.sync_index")

    monkeypatch.setattr(app, "load_config", lambda: object())
    monkeypatch.setattr(app, "sync_index", not_replaced)
    monkeypatch.setattr(app, "create_llm", lambda: FakeLLM())
    monkeypatch.delenv("TOP_K", raising=False)
    monkeypatch.delenv("MAX_UPLOAD_MB", raising=False)


def failing_with(error):
    def fail():
        raise error

    return fail


def exit_message(capsys) -> str:
    with pytest.raises(SystemExit) as exc_info:
        app.main()

    assert exc_info.value.code == 1
    output = capsys.readouterr()
    return output.out + output.err


def test_muestra_anadidos_reutilizados_y_borrados(tmp_path, monkeypatch, capsys):
    data_dir = tmp_path / "data"
    write(data_dir, "a.txt", "Hola.")
    model = FakeEmbedding()
    monkeypatch.setattr(
        app, "sync_index", partial(app_sync, data_dir, tmp_path / "chroma_db", model, CHUNKING)
    )

    def run():
        app.main()
        return capsys.readouterr().out.strip()

    assert run() == "Índice actualizado: 1 añadidos, 0 reutilizados, 0 borrados."
    assert run() == "Índice actualizado: 0 añadidos, 1 reutilizados, 0 borrados."
    write(data_dir, "b.txt", "Adiós.")
    assert run() == "Índice actualizado: 1 añadidos, 1 reutilizados, 0 borrados."
    (data_dir / "a.txt").unlink()
    assert run() == "Índice actualizado: 0 añadidos, 1 reutilizados, 1 borrados."
    (data_dir / "b.txt").unlink()
    assert run() == "Índice actualizado: 0 añadidos, 0 reutilizados, 1 borrados."


def _openai_errors():
    request = httpx.Request("POST", "https://api.openai.com/v1/embeddings")
    message = f"Incorrect API key {_SECRET}: MARCA-DEL-DOCUMENTO"

    def status(error_class, code):
        return error_class(message, response=httpx.Response(code, request=request), body=None)

    return [
        status(openai.AuthenticationError, 401),
        status(openai.RateLimitError, 429),
        openai.APIConnectionError(message=message, request=request),
        openai.APITimeoutError(request=request),
        OSError(message),
        ValueError(message),
    ]


@pytest.mark.parametrize("error", _openai_errors(), ids=lambda error: type(error).__name__)
def test_un_fallo_de_indexado_informa_el_tipo_sin_secretos(monkeypatch, capsys, error):
    monkeypatch.setattr(app, "sync_index", failing_with(error))

    message = exit_message(capsys)

    assert type(error).__name__ in message
    assert str(app.DEFAULT_INDEX_DIR) in message
    assert "sk-" not in message and "MARCA-DEL-DOCUMENTO" not in message


@pytest.mark.parametrize("step", ["load_config", "sync_index"])
def test_un_error_de_configuracion_muestra_su_mensaje(monkeypatch, capsys, step):
    monkeypatch.setattr(app, step, failing_with(ConfigError("CHUNK_SIZE debe ser un número")))

    assert "CHUNK_SIZE debe ser un número" in exit_message(capsys)


def test_no_oculta_una_interrupcion_del_usuario(monkeypatch):
    monkeypatch.setattr(app, "sync_index", failing_with(KeyboardInterrupt()))

    with pytest.raises(KeyboardInterrupt):
        app.main()


_RUN_APP = """
import sys
from functools import partial
from pathlib import Path

import dotenv
dotenv.load_dotenv = lambda *args, **kwargs: False

import app
from tests.index_factory import FakeEmbedding

data_dir, index_dir = sys.argv[1], Path(sys.argv[2])
app.DEFAULT_INDEX_DIR = index_dir
app.sync_index = partial(app.sync_index, data_dir, index_dir, FakeEmbedding())
app.main()
"""


@pytest.mark.parametrize("api_key", ["", "   "])
def test_sin_api_key_termina_sin_tocar_el_indice(tmp_path, api_key):
    index_dir = tmp_path / "chroma_db"

    process = run_python(_RUN_APP, tmp_path, index_dir, env={"OPENAI_API_KEY": api_key})

    assert process.returncode == 1
    assert "OPENAI_API_KEY" in process.stderr and "Traceback" not in process.stderr
    assert not index_dir.exists()


def _damage_database(index_dir):
    (index_dir / "chroma.sqlite3").write_bytes(b"basura" * 1000)
    return index_dir / "chroma.sqlite3"


def _replace_folder_with_file(index_dir):
    index_dir.write_text("no soy una carpeta")
    return index_dir


@pytest.mark.parametrize("damage", [_damage_database, _replace_folder_with_file])
def test_un_indice_ilegible_indica_la_carpeta_y_no_se_borra(tmp_path, damage):
    data_dir, index_dir = tmp_path / "data", tmp_path / "chroma_db"
    write(data_dir, "a.txt", text_about("gatos"))
    if damage is _damage_database:
        index_dir.mkdir()
    damaged = damage(index_dir)
    before = damaged.read_bytes()

    process = run_python(_RUN_APP, data_dir, index_dir, env={"OPENAI_API_KEY": "sk-falsa"})

    assert process.returncode == 1, process.stderr
    assert str(index_dir) in process.stderr
    assert "Traceback" not in process.stderr
    assert damaged.read_bytes() == before


@pytest.mark.parametrize("step", ["load_config", "sync_index"])
def test_si_falla_el_arranque_no_se_construye_la_interfaz(monkeypatch, interfaces, step):
    monkeypatch.setattr(app, step, failing_with(ConfigError("mal configurado")))

    with pytest.raises(SystemExit):
        app.main()

    assert interfaces == []


@pytest.mark.parametrize("clave", [None, "   "])
def test_sin_api_key_real_no_se_construye_la_interfaz(monkeypatch, interfaces, clave):
    monkeypatch.setattr(app, "load_config", config.load_config)
    # Sin esto se leería el .env de quien ejecuta las pruebas.
    monkeypatch.setattr(config, "load_dotenv", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    if clave is not None:
        monkeypatch.setenv("OPENAI_API_KEY", clave)

    with pytest.raises(SystemExit):
        app.main()

    assert interfaces == []


def test_main_lanza_una_vez_la_interfaz_solo_en_local(monkeypatch, interfaces):
    monkeypatch.setattr(app, "sync_index", indexed)

    app.main()

    [(motor, interfaz)] = interfaces
    [opciones] = interfaz.lanzamientos
    assert callable(motor)
    assert opciones["server_name"] == "127.0.0.1"
    assert opciones["share"] is False
    assert "overflow-wrap: anywhere" in opciones["css"]


def test_la_app_real_ignora_las_variables_que_la_abririan(monkeypatch):
    monkeypatch.setattr(app, "build_ui", build_ui)
    monkeypatch.setenv("GRADIO_SHARE", "True")
    monkeypatch.setenv("GRADIO_SERVER_NAME", "0.0.0.0")
    index = index_of(chunk("El capuchino cuesta 14.", "carta.txt"))
    monkeypatch.setattr(app, "sync_index", lambda: SyncResult(index, 1, 0, 0))
    llm = FakeLLM("Cuesta 14.", "¿Cuánto cuesta el té?", "No lo sé.")
    monkeypatch.setattr(app, "create_llm", lambda: llm)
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
        respuesta = cliente.predict("¿Cuánto cuesta el capuchino?", api_name="/chat")
        assert respuesta == ["Cuesta 14.", "**Fuentes:**\n- `carta.txt`"]
        assert cliente.predict("¿y el té?", api_name="/chat") == ["No lo sé.", "Sin fuentes"]
        assert "Persona: ¿Cuánto cuesta el capuchino?\nAsistente: Cuesta 14." in llm.prompt(1)
    finally:
        demo.close()


def test_un_top_k_invalido_no_abre_el_chat(monkeypatch, capsys, interfaces):
    monkeypatch.setenv("TOP_K", "cero")

    assert "TOP_K" in exit_message(capsys)
    assert interfaces == []


@pytest.mark.parametrize("raw", ["0", "abc"])
def test_un_limite_de_subida_invalido_no_indexa_ni_abre_el_chat(
    monkeypatch, capsys, interfaces, raw
):
    monkeypatch.setenv("MAX_UPLOAD_MB", raw)

    assert "MAX_UPLOAD_MB" in exit_message(capsys)
    assert interfaces == []


def test_lo_subido_se_puede_preguntar_sin_reiniciar(tmp_path, monkeypatch):
    data_dir, index_dir, model = tmp_path / "data", tmp_path / "chroma_db", FakeEmbedding()
    data_dir.mkdir()
    monkeypatch.setattr(app, "DEFAULT_DATA_DIR", data_dir)
    monkeypatch.setattr(app, "DEFAULT_INDEX_DIR", index_dir)
    monkeypatch.setattr(app, "sync_index", partial(app_sync, data_dir, index_dir, model, CHUNKING))
    monkeypatch.setattr(app, "add_file", partial(add_file, embed_model=model, chunking=CHUNKING))
    monkeypatch.setattr(app, "create_llm", lambda: FakeLLM("Cuesta 14."))
    creadas = []
    monkeypatch.setattr(
        app, "build_ui", lambda *args: creadas.append(args) or InterfazDePrueba()
    )
    app.main()
    [(motor, subir, limite_mb)] = creadas
    pdf = write_pdf(tmp_path / "carta.pdf", ["Portada.", "El capuchino cuesta 14."])

    [resultado] = subir([str(pdf)])
    respuesta = motor("¿Cuánto cuesta el capuchino?", [])

    assert (resultado.stored_as, limite_mb) == ("carta.pdf", 10)
    assert "carta.pdf (p. 2)" in respuesta["fuentes"]
