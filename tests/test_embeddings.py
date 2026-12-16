import socket
from types import SimpleNamespace

import pytest
from llama_index.core import MockEmbedding
from llama_index.embeddings.openai import OpenAIEmbedding
from pydantic import PrivateAttr

from src.webagent import config as config_module
from src.webagent.chunking import split_documents
from src.webagent.config import ChunkingConfig, ConfigError
from src.webagent.documents import DEFAULT_DATA_DIR, load_documents
from src.webagent.embeddings import create_embed_model, embed_chunks
from tests.chunking_factory import count_tokens, document, embedded_text, sentences


class RecordingEmbedding(MockEmbedding):
    """Mock que registra cada lote; el primer valor del vector depende del texto."""

    _batches: list = PrivateAttr(default_factory=list)
    _fail_on_batch: int | None = PrivateAttr(default=None)
    _wrong_size_for: str | None = PrivateAttr(default=None)

    def __init__(self, embed_dim=1536, fail_on_batch=None, wrong_size_for=None):
        super().__init__(embed_dim=embed_dim, embed_batch_size=100)
        self._fail_on_batch = fail_on_batch
        self._wrong_size_for = wrong_size_for

    @property
    def batches(self):
        return self._batches

    @property
    def texts(self):
        return [text for batch in self._batches for text in batch]

    def _get_text_embeddings(self, texts):
        self._batches.append(list(texts))
        if len(self._batches) == self._fail_on_batch:
            raise ConnectionError("cuota agotada")
        return [self._vector(text) for text in texts]

    def _vector(self, text):
        size = self.embed_dim
        if self._wrong_size_for and self._wrong_size_for in text:
            size -= 1
        return [float(len(text))] + [0.5] * (size - 1)


def chunks_for(count):
    return split_documents(
        [document(f"Texto número {'x' * index}.") for index in range(count)],
        ChunkingConfig(),
    )


@pytest.fixture
def sin_api_key(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)


def test_cada_chunk_recibe_el_vector_de_su_texto_en_lotes():
    chunks = chunks_for(250)
    model = RecordingEmbedding()

    result = embed_chunks(chunks, model)

    assert result == chunks
    assert [len(chunk.embedding) for chunk in result] == [1536] * 250
    assert [chunk.embedding[0] for chunk in result] == [
        float(len(embedded_text(chunk))) for chunk in result
    ]
    assert [len(batch) for batch in model.batches] == [100, 100, 50]


def test_documento_grande_queda_embebido_y_en_orden():
    chunks = split_documents([document(" ".join(sentences(6000)))], ChunkingConfig(64, 0))

    result = embed_chunks(chunks, MockEmbedding(embed_dim=1536))

    assert len(result) > 900
    assert all(len(chunk.embedding) == 1536 for chunk in result)
    assert result[0].text.startswith("Frase 0 ")
    assert "Frase 5999 " in result[-1].text


def test_volver_a_embeber_envia_el_mismo_texto():
    chunks = chunks_for(3)
    model = RecordingEmbedding()

    embed_chunks(chunks, model)
    result = embed_chunks(chunks, model)

    assert len(result) == 3
    assert model.batches[0] == model.batches[1]


@pytest.mark.parametrize(
    "model, error_type",
    [
        (RecordingEmbedding(fail_on_batch=2), ConnectionError),
        (RecordingEmbedding(embed_dim=8), ValueError),
        (RecordingEmbedding(embed_dim=1535), ValueError),
        (RecordingEmbedding(embed_dim=1537), ValueError),
        (RecordingEmbedding(embed_dim=3072), ValueError),
        (RecordingEmbedding(wrong_size_for="x" * 249), ValueError),
    ],
    ids=["falla el lote 2", "8", "1535", "1537", "3072", "solo el último vector"],
)
def test_un_fallo_no_deja_chunks_a_medias_ni_revela_datos(
    model, error_type, monkeypatch, caplog, capsys
):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secreta-123")
    chunks = chunks_for(250)

    with pytest.raises(error_type) as error:
        embed_chunks(chunks, model)

    assert all(chunk.embedding is None for chunk in chunks)
    captured = capsys.readouterr()
    output = str(error.value) + caplog.text + captured.out + captured.err
    assert "sk-secreta-123" not in output
    assert "Texto número" not in output


def test_el_texto_que_recibe_la_api_no_supera_el_tamano(monkeypatch):
    received = []

    def create(input, **kwargs):
        received.extend(input)
        vectors = [SimpleNamespace(embedding=[0.5] * 1536) for _ in input]
        return SimpleNamespace(data=vectors)

    model = OpenAIEmbedding(model="text-embedding-3-small", api_key="sk-test-123")
    client = SimpleNamespace(embeddings=SimpleNamespace(create=create))
    monkeypatch.setattr(OpenAIEmbedding, "_get_client", lambda self: client)
    index_text = "\n".join(str(number) for number in range(2000))

    embed_chunks(split_documents([document(index_text)], ChunkingConfig(128, 20)), model)

    assert received
    assert max(count_tokens(text) for text in received) <= 128


def test_menos_vectores_que_chunks_no_deja_ninguno_asignado(monkeypatch):
    chunks = chunks_for(3)
    model = MockEmbedding(embed_dim=1536)
    monkeypatch.setattr(
        MockEmbedding, "get_text_embedding_batch", lambda self, texts: [[0.5] * 1536] * 2
    )

    with pytest.raises(ValueError):
        embed_chunks(chunks, model)

    assert all(chunk.embedding is None for chunk in chunks)


def test_solo_nombre_y_texto_llegan_al_modelo():
    source = document(
        "Contenido.", file_path=r"C:\Users\persona\data\nota.txt", page_label="7"
    )
    model = RecordingEmbedding()

    [chunk] = embed_chunks(split_documents([source], ChunkingConfig()), model)

    assert model.texts == ["file_name: nota.txt\n\nContenido."]
    assert chunk.metadata["page_label"] == "7"


def test_los_ejemplos_de_data_no_envian_rutas_ni_otros_metadatos():
    documents = load_documents(DEFAULT_DATA_DIR)
    model = RecordingEmbedding()

    chunks = embed_chunks(split_documents(documents, ChunkingConfig()), model)

    assert {chunk.metadata["file_name"] for chunk in chunks} >= {
        "ejemplo.csv", "ejemplo.docx", "ejemplo.pdf", "ejemplo.txt"
    }
    for chunk, text in zip(chunks, model.texts):
        assert text == f"file_name: {chunk.metadata['file_name']}\n\n{chunk.text}"
        assert str(DEFAULT_DATA_DIR) not in text


def test_el_modelo_por_defecto_es_text_embedding_3_small(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-123")
    monkeypatch.setattr(socket.socket, "connect", _no_network)

    model = create_embed_model()

    assert isinstance(model, OpenAIEmbedding)
    assert model.model_name == "text-embedding-3-small"


@pytest.mark.parametrize("value", [None, "", "   "])
def test_sin_modelo_ni_api_key_lanza_config_error(sin_api_key, monkeypatch, value):
    if value is not None:
        monkeypatch.setenv("OPENAI_API_KEY", value)

    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        embed_chunks(chunks_for(1))


def test_lista_vacia_no_llama_al_modelo():
    model = RecordingEmbedding()

    assert embed_chunks(split_documents([], ChunkingConfig()), model) == []
    assert embed_chunks(split_documents([document("  ")], ChunkingConfig()), model) == []
    assert model.batches == []


def test_lista_vacia_sin_modelo_no_exige_api_key(sin_api_key):
    assert embed_chunks([]) == []


def _no_network(*args, **kwargs):
    raise AssertionError("intento de conexión de red")
