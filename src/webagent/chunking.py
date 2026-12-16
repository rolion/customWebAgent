"""División de documentos en chunks."""

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import TextNode

from src.webagent.config import SIZE_MARGIN, ChunkingConfig, load_chunking_config

# El único metadato que acompaña al texto hacia OpenAI; la ruta local nunca sale.
_SHARED_METADATA_KEY = "file_name"


def split_documents(
    documents: list[Document], config: ChunkingConfig | None = None
) -> list[TextNode]:
    """Divide cada documento en chunks, sin modificar los documentos recibidos."""
    config = config or load_chunking_config()
    splitter = SentenceSplitter(
        chunk_size=config.chunk_size - SIZE_MARGIN, chunk_overlap=config.chunk_overlap
    )
    chunks = splitter.get_nodes_from_documents(
        [_with_private_metadata_hidden(document) for document in documents]
    )
    # Un documento sin texto produce un chunk vacío.
    return [chunk for chunk in chunks if chunk.text.strip()]


def _with_private_metadata_hidden(document: Document) -> Document:
    hidden_keys = [key for key in document.metadata if key != _SHARED_METADATA_KEY]
    return document.model_copy(
        update={
            "excluded_embed_metadata_keys": hidden_keys,
            "excluded_llm_metadata_keys": hidden_keys,
        }
    )
