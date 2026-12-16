import pytest

import app
from src.webagent.config import ConfigError


def test_main_sale_con_codigo_distinto_de_cero_si_falta_api_key(monkeypatch, capsys):
    def load_config_que_falla():
        raise ConfigError("Falta OPENAI_API_KEY. Copia .env.example a .env y completa tu API key.")

    monkeypatch.setattr(app, "load_config", load_config_que_falla)

    with pytest.raises(SystemExit) as exc_info:
        app.main()

    assert exc_info.value.code != 0
    assert "OPENAI_API_KEY" in capsys.readouterr().err


def test_main_continua_si_la_api_key_esta_configurada(monkeypatch):
    monkeypatch.setattr(app, "load_config", lambda: object())

    app.main()
