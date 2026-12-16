"""Lo que no necesita OpenAI funciona en un proceso nuevo sin API key ni red."""

import os
import subprocess
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]

_SCRIPT = """
import socket

def no_network(*args, **kwargs):
    raise AssertionError("intento de conexion de red")

socket.socket.connect = no_network

import dotenv
dotenv.load_dotenv = lambda *args, **kwargs: False

from llama_index.core import Document, MockEmbedding
from src.webagent.chunking import split_documents
from src.webagent.embeddings import embed_chunks

chunks = split_documents([Document(text="Hola mundo.", metadata={"file_name": "a.txt"})])
[chunk] = embed_chunks(chunks, MockEmbedding(embed_dim=1536))
print(len(chunk.embedding))
"""


def test_dividir_y_embeber_con_mock_funciona_sin_api_key_ni_red():
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in {"OPENAI_API_KEY", "CHUNK_SIZE", "CHUNK_OVERLAP"}
    }

    result = subprocess.run(
        [sys.executable, "-c", _SCRIPT],
        cwd=_PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "1536"
