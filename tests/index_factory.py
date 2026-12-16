"""Modelo falso y utilidades compartidas por las pruebas del índice."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import chromadb
import numpy
from chromadb.config import Settings
from llama_index.core.base.embeddings.base import BaseEmbedding
from pydantic import Field

from src.webagent.config import ChunkingConfig
from src.webagent.index import COLLECTION_NAME, sync_index

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHUNKING = ChunkingConfig(chunk_size=64, chunk_overlap=0)


class FakeEmbedding(BaseEmbedding):
    """Vectores deterministas de 1536 valores; registra los lotes recibidos."""

    model_name: str = "modelo-falso"
    batches: list = Field(default_factory=list)
    queries: list = Field(default_factory=list)
    fail_on_batch: int = 0
    vector_size: int = 1536

    @property
    def texts(self) -> list[str]:
        return [text for batch in self.batches for text in batch]

    def _vector(self, text: str) -> list[float]:
        seed = int.from_bytes(hashlib.sha256(text.encode()).digest())
        return numpy.random.default_rng(seed).uniform(-1, 1, self.vector_size).tolist()

    def _get_text_embeddings(self, texts: list[str]) -> list[list[float]]:
        self.batches.append(list(texts))
        if len(self.batches) == self.fail_on_batch:
            raise RuntimeError("la API falló")
        return [self._vector(text) for text in texts]

    def _get_text_embedding(self, text: str) -> list[float]:
        return self._get_text_embeddings([text])[0]

    def _get_query_embedding(self, query: str) -> list[float]:
        self.queries.append(query)
        return self._vector(query)

    async def _aget_query_embedding(self, query: str) -> list[float]:
        return self._get_query_embedding(query)


def text_about(topic: str, count: int = 12) -> str:
    """Frases numeradas: varios chunks con texto distinto."""
    return " ".join(f"La frase {index} trata sobre {topic}." for index in range(count))


def write(data_dir: Path, name: str, text: str) -> Path:
    path = data_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def sync(data_dir, index_dir, model=None, chunking=CHUNKING):
    return sync_index(data_dir, index_dir, model or FakeEmbedding(), chunking)


def stored(index_dir: Path) -> dict:
    """Estado del índice: identificador -> (texto, vector), leído de la colección."""
    client = chromadb.PersistentClient(
        path=str(index_dir), settings=Settings(anonymized_telemetry=False)
    )
    collection = client.get_collection(COLLECTION_NAME, embedding_function=None)
    content = collection.get(include=["documents", "embeddings"])
    return {
        chunk_id: (text, tuple(vector))
        for chunk_id, text, vector in zip(
            content["ids"], content["documents"], content["embeddings"]
        )
    }


def run_python(script: str, *args, env: dict | None = None) -> subprocess.CompletedProcess:
    """Ejecuta `script` en un proceso nuevo, como en un reinicio de la app."""
    return subprocess.run(
        [sys.executable, "-c", script, *map(str, args)],
        cwd=PROJECT_ROOT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})},
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
