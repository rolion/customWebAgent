import pytest
from llama_index.core import Document
from openai import OpenAI

from src.webagent.chunking import split_documents
from src.webagent.config import ChunkingConfig, load_config
from src.webagent.embeddings import embed_chunks


@pytest.mark.integration
def test_llamada_minima_a_openai_responde_sin_error():
    config = load_config()
    client = OpenAI(api_key=config.openai_api_key)

    response = client.models.list()

    assert len(response.data) > 0


@pytest.mark.integration
def test_embeddings_reales_miden_1536():
    documents = [Document(text="Hola."), Document(text="Adiós.")]

    chunks = embed_chunks(split_documents(documents, ChunkingConfig()))

    assert [len(chunk.embedding) for chunk in chunks] == [1536, 1536]
