"""Índice vectorial persistente en Chroma, sincronizado con la carpeta de documentos."""

import hashlib
import json
import logging
import os
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.config import Settings
from llama_index.core import VectorStoreIndex
from llama_index.core.base.embeddings.base import BaseEmbedding
from llama_index.core.schema import MetadataMode, TextNode
from llama_index.vector_stores.chroma import ChromaVectorStore

from src.webagent.chunking import split_documents
from src.webagent.config import ChunkingConfig
from src.webagent.documents import DEFAULT_DATA_DIR, load_documents, load_file
from src.webagent.embeddings import create_embed_model, embed_chunks

DEFAULT_INDEX_DIR = Path(__file__).resolve().parents[2] / "chroma_db"
COLLECTION_NAME = "documentos"

logger = logging.getLogger(__name__)


class NameTooLongError(ValueError):
    """El nombre del archivo no cabe en un chunk."""


@dataclass(frozen=True)
class SyncResult:
    index: VectorStoreIndex
    added: int
    reused: int
    removed: int


def sync_index(
    data_dir: Path | str = DEFAULT_DATA_DIR,
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embed_model: BaseEmbedding | None = None,
    chunking: ChunkingConfig | None = None,
) -> SyncResult:
    """Deja el índice igual que `data_dir`, pidiendo embeddings solo de lo nuevo.

    Si falla la generación de embeddings no se escribe nada. Lo sobrante se borra
    después de añadir, así un fallo nunca deja el índice con menos contenido.
    """
    embed_model = embed_model or create_embed_model()
    chunks = split_documents(load_documents(data_dir), chunking)
    if not chunks:
        logger.warning("No hay documentos para indexar en %s", data_dir)
    _assign_ids(chunks, data_dir, embed_model.model_name)

    client, collection = _open_collection(index_dir)
    vector_store = ChromaVectorStore(chroma_collection=collection)

    stored_ids = set(collection.get(include=[])["ids"])
    new_chunks = [chunk for chunk in chunks if chunk.node_id not in stored_ids]
    stale_ids = sorted(stored_ids - {chunk.node_id for chunk in chunks})

    batch_size = _max_batch_size(client)
    for batch in _batches(embed_chunks(new_chunks, embed_model), batch_size):
        vector_store.add(batch)
    for batch in _batches(stale_ids, batch_size):
        collection.delete(ids=batch)

    return SyncResult(
        # Sin el modelo explícito, las consultas usarían el global de LlamaIndex.
        index=VectorStoreIndex.from_vector_store(vector_store, embed_model=embed_model),
        added=len(new_chunks),
        reused=len(chunks) - len(new_chunks),
        removed=len(stale_ids),
    )


def add_file(
    path: Path | str,
    data_dir: Path | str = DEFAULT_DATA_DIR,
    index_dir: Path | str = DEFAULT_INDEX_DIR,
    embed_model: BaseEmbedding | None = None,
    chunking: ChunkingConfig | None = None,
) -> int:
    """Indexa solo `path`, un archivo nuevo de `data_dir`; devuelve cuántos chunks añadió.

    Usa los mismos identificadores que `sync_index`, así el próximo arranque no paga
    de nuevo. Si algo falla, el índice no conserva nada de este archivo.
    """
    documents = load_file(Path(path))
    try:
        chunks = split_documents(documents, chunking)
    except ValueError as error:
        raise NameTooLongError(str(error)) from error
    if not chunks:
        return 0

    embed_model = embed_model or create_embed_model()
    _assign_ids(chunks, data_dir, embed_model.model_name)
    embed_chunks(chunks, embed_model)

    client, collection = _open_collection(index_dir)
    batch_size = _max_batch_size(client)
    # Restos de un archivo con el mismo nombre borrado a mano con la app abierta.
    for batch in _batches(_ids_of_file(collection, path), batch_size):
        collection.delete(ids=batch)

    vector_store = ChromaVectorStore(chroma_collection=collection)
    try:
        for batch in _batches(chunks, batch_size):
            vector_store.add(batch)
    # BaseException: Chroma puede fallar con una PanicException.
    except BaseException:
        _discard(collection, [chunk.node_id for chunk in chunks], batch_size)
        raise
    return len(chunks)


def _open_collection(index_dir: Path | str):
    client = chromadb.PersistentClient(
        path=str(index_dir), settings=Settings(anonymized_telemetry=False)
    )
    collection = client.get_or_create_collection(
        COLLECTION_NAME,
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )
    return client, collection


def _assign_ids(chunks: list[TextNode], data_dir: Path | str, model_name: str) -> None:
    for chunk, chunk_id in zip(chunks, chunk_ids(chunks, data_dir, model_name)):
        chunk.id_ = chunk_id


def _ids_of_file(collection, path: Path | str) -> list[str]:
    def normalized(file_path) -> str:
        return os.path.normcase(os.path.abspath(file_path))

    content = collection.get(include=["metadatas"])
    target = normalized(path)
    return [
        chunk_id
        for chunk_id, metadata in zip(content["ids"], content["metadatas"])
        if normalized(metadata["file_path"]) == target
    ]


def _discard(collection, ids: list[str], batch_size: int) -> None:
    try:
        for batch in _batches(ids, batch_size):
            collection.delete(ids=batch)
    except BaseException as error:
        # No tapa el fallo original; la próxima sincronización borra lo que sobre.
        logger.error("No se pudo deshacer el indexado (%s)", type(error).__name__)


def chunk_ids(chunks: list[TextNode], data_dir: Path | str, model_name: str) -> list[str]:
    """Un identificador por chunk, igual en cada ejecución.

    Depende solo del modelo, la ruta dentro de `data_dir`, la página y el texto que
    se embebe: fechas o ubicación del proyecto no obligan a pagar de nuevo.
    """
    repetitions = Counter()
    ids = []
    for chunk in chunks:
        key = (
            model_name,
            _relative_path(chunk.metadata["file_path"], data_dir),
            chunk.metadata.get("page_label"),
            chunk.get_content(MetadataMode.EMBED),
        )
        ids.append(_digest(*key, repetitions[key]))
        repetitions[key] += 1
    return ids


def _relative_path(file_path: str, data_dir: Path | str) -> str:
    relative = os.path.relpath(os.path.abspath(file_path), os.path.abspath(data_dir))
    return Path(relative).as_posix()


def _digest(*parts) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def _max_batch_size(client) -> int:
    # ChromaVectorStore parte en lotes mayores que los que Chroma admite.
    return client.get_max_batch_size()


def _batches(items: list, size: int):
    for start in range(0, len(items), size):
        yield items[start : start + size]
