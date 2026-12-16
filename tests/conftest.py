"""Configuración compartida de las grabaciones HTTP."""

import os

import pytest

# Las pruebas no deben salir a la red; Gradio lo hace si la telemetría está activa.
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"


def _keep_only_content_type(response):
    # Las cabeceras reales identifican la organización y el proyecto, y traen cookies.
    response["headers"] = {
        name: value
        for name, value in response["headers"].items()
        if name.lower() == "content-type"
    }
    return response


def _keep_only_needed_request_headers(request):
    request.headers = {"content-type": "application/json"}
    return request


@pytest.fixture(scope="module")
def vcr_config():
    return {
        # Lista blanca: la petición grabada no lleva la key ni datos de la máquina.
        "before_record_request": _keep_only_needed_request_headers,
        "before_record_response": _keep_only_content_type,
        "decode_compressed_response": True,
        "match_on": ["method", "uri", "body"],
    }
