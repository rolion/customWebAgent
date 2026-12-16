"""Reproduce una respuesta real de OpenAI grabada una vez: sin costo, red ni API key.

Para volver a grabarla (gasta crédito):
    pytest tests/test_embeddings_recorded.py --record-mode=rewrite
"""

import pytest
from llama_index.core import Document
from llama_index.embeddings.openai import OpenAIEmbedding

from src.webagent.chunking import split_documents
from src.webagent.config import ChunkingConfig, load_config
from src.webagent.embeddings import EMBEDDING_MODEL, embed_chunks


def _keep_only_content_type(response):
    # Las cabeceras reales identifican la organización y el proyecto, y traen cookies.
    response["headers"] = {
        name: value
        for name, value in response["headers"].items()
        if name.lower() == "content-type"
    }
    return response


@pytest.fixture(scope="module")
def vcr_config():
    return {
        # Lista blanca: la petición grabada no lleva la key ni datos de la máquina.
        "before_record_request": _keep_only_needed_request_headers,
        "before_record_response": _keep_only_content_type,
        "decode_compressed_response": True,
        "match_on": ["method", "uri", "body"],
    }


def _keep_only_needed_request_headers(request):
    request.headers = {"content-type": "application/json"}
    return request


@pytest.mark.vcr
def test_la_respuesta_real_grabada_produce_embeddings(record_mode):
    api_key = "sk-grabada" if record_mode == "none" else load_config().openai_api_key
    model = OpenAIEmbedding(model=EMBEDDING_MODEL, api_key=api_key)
    documents = [Document(text="Hola."), Document(text="Adiós.")]

    chunks = embed_chunks(split_documents(documents, ChunkingConfig()), model)

    assert [len(chunk.embedding) for chunk in chunks] == [1536, 1536]
    assert chunks[0].embedding != chunks[1].embedding
