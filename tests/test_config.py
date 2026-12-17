import pytest
from dotenv import load_dotenv

from src.webagent import config as config_module
from src.webagent.config import (
    ChunkingConfig,
    ConfigError,
    load_chunking_config,
    load_config,
    load_query_config,
    load_upload_config,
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


# --- consulta ---


@pytest.fixture
def entorno_sin_top_k(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.delenv("TOP_K", raising=False)


@pytest.mark.parametrize("raw, expected", [(None, 3), ("", 3), ("1", 1), (" 4 ", 4), ("100", 100)])
def test_top_k_sale_del_entorno_y_por_defecto_es_3(entorno_sin_top_k, monkeypatch, raw, expected):
    if raw is not None:
        monkeypatch.setenv("TOP_K", raw)

    assert load_query_config().top_k == expected


def test_el_parametro_top_k_tiene_prioridad_y_no_lee_el_entorno(entorno_sin_top_k, monkeypatch):
    monkeypatch.setenv("TOP_K", "no es un número")

    assert load_query_config(top_k=5).top_k == 5


@pytest.mark.parametrize("raw", ["0", "-1", "abc", "2.5"])
def test_un_top_k_invalido_en_el_entorno_lanza_config_error(entorno_sin_top_k, monkeypatch, raw):
    monkeypatch.setenv("TOP_K", raw)

    with pytest.raises(ConfigError, match="TOP_K"):
        load_query_config()


@pytest.mark.parametrize("top_k", [0, -1, "3", 2.5, True])
def test_un_parametro_top_k_invalido_lanza_config_error(entorno_sin_top_k, top_k):
    with pytest.raises(ConfigError, match="top_k"):
        load_query_config(top_k=top_k)


@pytest.fixture
def entorno_sin_limite(monkeypatch):
    # Sin esto se leería el .env de quien ejecuta las pruebas.
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.delenv("MAX_UPLOAD_MB", raising=False)


@pytest.mark.parametrize(
    "raw, expected", [(None, 10), ("", 10), ("1", 1), (" 25 ", 25), ("100000", 100000)]
)
def test_el_limite_de_subida_sale_del_entorno_y_por_defecto_es_10(
    entorno_sin_limite, monkeypatch, raw, expected
):
    if raw is not None:
        monkeypatch.setenv("MAX_UPLOAD_MB", raw)

    config = load_upload_config()

    assert (config.max_mb, config.max_bytes) == (expected, expected * 1_048_576)


@pytest.mark.parametrize("raw", ["0", "-1", "abc", "1.5", "10MB"])
def test_un_limite_de_subida_invalido_lanza_config_error(entorno_sin_limite, monkeypatch, raw):
    monkeypatch.setenv("MAX_UPLOAD_MB", raw)

    with pytest.raises(ConfigError, match="MAX_UPLOAD_MB"):
        load_upload_config()
