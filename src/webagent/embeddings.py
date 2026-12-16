"""Embeddings de los chunks con el modelo de OpenAI."""

from llama_index.core.base.embeddings.base import BaseEmbedding
from llama_index.core.schema import MetadataMode, TextNode
from llama_index.embeddings.openai import OpenAIEmbedding

from src.webagent.config import load_config

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536


def create_embed_model() -> BaseEmbedding:
    return OpenAIEmbedding(model=EMBEDDING_MODEL, api_key=load_config().openai_api_key)


def embed_chunks(
    chunks: list[TextNode], embed_model: BaseEmbedding | None = None
) -> list[TextNode]:
    """Asigna a cada chunk su embedding; si algo falla, no modifica ninguno."""
    if not chunks:
        return []

    embed_model = embed_model or create_embed_model()
    vectors = embed_model.get_text_embedding_batch(
        [chunk.get_content(MetadataMode.EMBED) for chunk in chunks]
    )
    _check_vectors(vectors, expected_count=len(chunks))

    for chunk, vector in zip(chunks, vectors):
        chunk.embedding = vector
    return chunks


def _check_vectors(vectors: list[list[float]], expected_count: int) -> None:
    if len(vectors) != expected_count:
        raise ValueError(
            f"El modelo devolvió {len(vectors)} embeddings para {expected_count} chunks."
        )
    for vector in vectors:
        if len(vector) != EMBEDDING_DIMENSION:
            raise ValueError(
                f"El modelo devolvió un embedding de {len(vector)} dimensiones; "
                f"se esperaban {EMBEDDING_DIMENSION}."
            )
