"""División de documentos en chunks."""

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import MetadataMode, TextNode
from llama_index.core.utils import get_tokenizer

from src.webagent.config import SIZE_MARGIN, ChunkingConfig, load_chunking_config

# El único metadato que acompaña al texto hacia OpenAI; la ruta local nunca sale.
_SHARED_METADATA_KEY = "file_name"


def split_documents(
    documents: list[Document], config: ChunkingConfig | None = None
) -> list[TextNode]:
    """Divide cada documento en chunks, sin modificar los documentos recibidos."""
    config = config or load_chunking_config()
    return [
        chunk
        for document in documents
        for chunk in _split_within_size(_with_private_metadata_hidden(document), config)
    ]


def _split_within_size(document: Document, config: ChunkingConfig) -> list[TextNode]:
    """Divide con un tamaño objetivo cada vez menor hasta que ningún chunk se pase.

    El divisor suma los tokens de cada fragmento por separado, y el texto unido
    puede medir algo más. Si ya no cabe el nombre del archivo, lanza ValueError.
    """
    target_size = config.chunk_size - SIZE_MARGIN
    while True:
        chunks = _split(document, target_size, config.chunk_overlap)
        excess = max(map(_count_sent_tokens, chunks), default=0) - config.chunk_size
        if excess <= 0:
            return chunks
        target_size -= excess


def _split(document: Document, size: int, overlap: int) -> list[TextNode]:
    splitter = SentenceSplitter(
        chunk_size=size,
        chunk_overlap=min(overlap, size - 1),
        tokenizer=_longest_tokenization,
    )
    chunks = splitter.get_nodes_from_documents([document])
    # Un documento sin texto produce un chunk vacío.
    return [chunk for chunk in chunks if chunk.text.strip()]


def _longest_tokenization(text: str) -> list:
    """Mide el texto tal cual y tal como se envía; cuenta el caso más largo."""
    tokenize = get_tokenizer()
    return max(tokenize(text), tokenize(_as_sent(text)), key=len)


def _as_sent(text: str) -> str:
    # OpenAIEmbedding cambia los saltos de línea por espacios, y eso suma tokens.
    return text.replace("\n", " ")


def _count_sent_tokens(chunk: TextNode) -> int:
    return len(get_tokenizer()(_as_sent(chunk.get_content(MetadataMode.EMBED))))


def _with_private_metadata_hidden(document: Document) -> Document:
    hidden_keys = [key for key in document.metadata if key != _SHARED_METADATA_KEY]
    return document.model_copy(
        update={
            "excluded_embed_metadata_keys": hidden_keys,
            "excluded_llm_metadata_keys": hidden_keys,
        }
    )
