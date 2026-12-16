import pytest

from src.webagent import config as config_module
from src.webagent.config import ConfigError, load_config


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
