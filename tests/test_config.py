import pytest

from src.webagent.config import ConfigError, load_config


def test_load_config_sin_api_key_lanza_error_claro(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)

    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_config()


def test_load_config_con_api_key_devuelve_config(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    monkeypatch.chdir(tmp_path)

    config = load_config()

    assert config.openai_api_key == "sk-test-123"
