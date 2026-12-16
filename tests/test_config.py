import pytest
from dotenv import load_dotenv

from src.webagent import config as config_module
from src.webagent.config import (
    ChunkingConfig,
    ConfigError,
    load_chunking_config,
    load_config,
)


def test_load_config_sin_api_key_lanza_error_claro(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_config()


def test_load_config_con_api_key_devuelve_config(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")

    config = load_config()

    assert config.openai_api_key == "sk-test-123"


def test_load_config_con_api_key_en_blanco_lanza_error_claro(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "   ")

    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_config()


# --- chunking ---


@pytest.fixture
def entorno_limpio(monkeypatch, tmp_path):
    """Aísla del .env real: load_dotenv solo lee el .env temporal de la prueba."""
    env_file = tmp_path / ".env"
    monkeypatch.setattr(config_module, "load_dotenv", lambda: load_dotenv(env_file))
    for name in ("CHUNK_SIZE", "CHUNK_OVERLAP"):
        # setenv previo para que monkeypatch deshaga lo que load_dotenv añada.
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    return env_file


def test_sin_variables_usa_512_y_50(entorno_limpio):
    assert load_chunking_config() == ChunkingConfig(chunk_size=512, chunk_overlap=50)


def test_lee_los_valores_del_entorno(entorno_limpio, monkeypatch):
    monkeypatch.setenv("CHUNK_SIZE", "128")
    monkeypatch.setenv("CHUNK_OVERLAP", "20")

    assert load_chunking_config() == ChunkingConfig(128, 20)


def test_lee_los_valores_de_dotenv(entorno_limpio):
    entorno_limpio.write_text("CHUNK_SIZE=128\nCHUNK_OVERLAP=20\n", encoding="utf-8")

    assert load_chunking_config() == ChunkingConfig(128, 20)


def test_el_entorno_gana_a_dotenv_aunque_este_vacio(entorno_limpio, monkeypatch):
    entorno_limpio.write_text("CHUNK_SIZE=128\nCHUNK_OVERLAP=20\n", encoding="utf-8")
    monkeypatch.setenv("CHUNK_SIZE", "256")
    monkeypatch.setenv("CHUNK_OVERLAP", "")

    assert load_chunking_config() == ChunkingConfig(256, 50)


@pytest.mark.parametrize("blank", ["", "   "])
def test_valor_vacio_en_el_entorno_usa_el_defecto(entorno_limpio, monkeypatch, blank):
    monkeypatch.setenv("CHUNK_SIZE", blank)
    monkeypatch.setenv("CHUNK_OVERLAP", "20")

    assert load_chunking_config() == ChunkingConfig(512, 20)


def test_valor_vacio_en_dotenv_usa_el_defecto(entorno_limpio):
    entorno_limpio.write_text("CHUNK_SIZE=\nCHUNK_OVERLAP=\n", encoding="utf-8")

    assert load_chunking_config() == ChunkingConfig(512, 50)


@pytest.mark.parametrize(
    "name, value",
    [
        ("CHUNK_SIZE", "abc"),
        ("CHUNK_SIZE", "12.5"),
        ("CHUNK_SIZE", "0"),
        ("CHUNK_SIZE", "-1"),
        ("CHUNK_OVERLAP", "abc"),
        ("CHUNK_OVERLAP", "1.5"),
        ("CHUNK_OVERLAP", "-1"),
    ],
)
def test_valor_invalido_nombra_la_variable(entorno_limpio, monkeypatch, name, value):
    monkeypatch.setenv(name, value)

    with pytest.raises(ConfigError, match=name):
        load_chunking_config()


@pytest.mark.parametrize(
    "size, overlap", [("100", "100"), ("100", "95"), ("128", "123"), ("512", "511"), ("40", None)]
)
def test_overlap_sin_margen_nombra_ambas_variables(entorno_limpio, monkeypatch, size, overlap):
    monkeypatch.setenv("CHUNK_SIZE", size)
    if overlap is not None:
        monkeypatch.setenv("CHUNK_OVERLAP", overlap)

    with pytest.raises(ConfigError) as error:
        load_chunking_config()

    assert "CHUNK_SIZE" in str(error.value)
    assert "CHUNK_OVERLAP" in str(error.value)


@pytest.mark.parametrize("size, overlap", [(100, 94), (100, 0), (128, 122), (512, 506)])
def test_overlap_en_el_limite_es_valido(entorno_limpio, monkeypatch, size, overlap):
    monkeypatch.setenv("CHUNK_SIZE", str(size))
    monkeypatch.setenv("CHUNK_OVERLAP", str(overlap))

    assert load_chunking_config() == ChunkingConfig(size, overlap)
