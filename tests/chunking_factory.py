"""Datos y medidas compartidos por las pruebas de chunking y embeddings."""

from llama_index.core import Document
from llama_index.core.schema import MetadataMode
from llama_index.core.utils import get_tokenizer


def sentences(count: int, prefix: str = "Frase") -> list[str]:
    """Frases numeradas de unos 10 tokens: el texto repetido entre chunks es inequívoco."""
    return [f"{prefix} {index} habla del agente y sus documentos." for index in range(count)]


def document(text: str, **metadata) -> Document:
    return Document(text=text, metadata={"file_name": "nota.txt", **metadata})


def count_tokens(text: str) -> int:
    return len(get_tokenizer()(text))


def embedded_text(chunk) -> str:
    return chunk.get_content(MetadataMode.EMBED)


def max_sent_tokens(chunk) -> int:
    """OpenAIEmbedding cambia los saltos de línea por espacios antes de enviar."""
    text = embedded_text(chunk)
    return max(count_tokens(text), count_tokens(text.replace("\n", " ")))


def shared_text(first: str, second: str) -> str:
    """El final más largo de `first` que es también el inicio de `second`."""
    for length in range(min(len(first), len(second)), 0, -1):
        if first.endswith(second[:length]):
            return second[:length]
    return ""
