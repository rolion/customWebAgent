"""LLM falso e índices con orden de similitud conocido para las pruebas del motor."""

import math

from llama_index.core import VectorStoreIndex
from llama_index.core.llms import ChatMessage, ChatResponse
from llama_index.core.schema import TextNode

from src.webagent.index import DEFAULT_INDEX_DIR
from tests.index_factory import FakeEmbedding


class FakeLLM:
    """Registra cada llamada y contesta, en orden, lo programado (o lanza el error)."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls: list[list[ChatMessage]] = []

    def chat(self, messages):
        self.calls.append(list(messages))
        reply = self.replies.pop(0) if self.replies else "Respuesta."
        if isinstance(reply, BaseException):
            raise reply
        return ChatResponse(message=ChatMessage(role="assistant", content=reply))

    def prompt(self, call: int = -1) -> str:
        return "\n".join(message.content or "" for message in self.calls[call])


class FixedQueryEmbedding(FakeEmbedding):
    """Toda consulta apunta a [1, 0]: el orden lo fijan los vectores de los chunks."""

    def _get_query_embedding(self, query: str) -> list[float]:
        self.queries.append(query)
        return [1.0, 0.0]


def chunk(text: str, path: str, page: str | None = None) -> TextNode:
    """Chunk como los del índice; `path` es relativa a la carpeta de datos o absoluta."""
    file_path = path if ":" in path or path.startswith("/") else str(data_dir() / path)
    metadata = {"file_name": path.replace("\\", "/").split("/")[-1], "file_path": file_path}
    if page:
        metadata["page_label"] = page
    return TextNode(text=text, metadata=metadata)


def data_dir():
    # Carpeta ficticia: las fuentes se calculan sin tocar el disco.
    return DEFAULT_INDEX_DIR.parent / "datos-de-prueba"


def index_of(*chunks: TextNode, embed_model=None) -> VectorStoreIndex:
    """Índice en memoria cuyos chunks salen en el orden recibido."""
    for position, node in enumerate(chunks):
        angle = position * math.pi / (2 * len(chunks) + 2)
        node.embedding = [math.cos(angle), math.sin(angle)]
    return VectorStoreIndex(list(chunks), embed_model=embed_model or FixedQueryEmbedding())


def numbered_chunks(count: int) -> list[TextNode]:
    return [chunk(f"Contenido número {number}.", f"archivo{number}.txt") for number in range(count)]
