import pytest
from openai import OpenAI

from src.webagent.config import load_config


@pytest.mark.integration
def test_llamada_minima_a_openai_responde_sin_error():
    config = load_config()
    client = OpenAI(api_key=config.openai_api_key)

    response = client.models.list()

    assert len(response.data) > 0
