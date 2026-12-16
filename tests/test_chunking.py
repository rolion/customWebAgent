import random

import pytest
from llama_index.core.schema import MetadataMode, TextNode

from src.webagent import config as config_module
from src.webagent.chunking import split_documents
from src.webagent.config import ChunkingConfig
from tests.chunking_factory import (
    count_tokens,
    document,
    max_sent_tokens,
    sentences,
    shared_text,
)


def assert_within_size(chunks, size):
    assert chunks
    assert max(max_sent_tokens(chunk) for chunk in chunks) <= size


def consecutive_shared(chunks):
    return [shared_text(a.text, b.text) for a, b in zip(chunks, chunks[1:])]


def test_documento_largo_produce_chunks_dentro_del_tamano():
    text_sentences = sentences(250)

    chunks = split_documents([document(" ".join(text_sentences))], ChunkingConfig(512, 50))

    assert len(chunks) > 1
    assert all(isinstance(chunk, TextNode) for chunk in chunks)
    assert_within_size(chunks, 512)
    positions = [
        next(i for i, chunk in enumerate(chunks) if sentence in chunk.text)
        for sentence in text_sentences
    ]
    assert positions == sorted(positions)


@pytest.mark.parametrize("size", [64, 128, 512, 1024])
@pytest.mark.parametrize("file_name", ["a.txt", "informe anual de ventas y compras 2026.pdf"])
def test_ningun_chunk_supera_el_tamano_con_textos_variados(size, file_name):
    words = "casa índice café ñandú 2026 -- https://x.y/z () ¿qué? 漢字 😀 • a,b,c".split()
    separators = [" ", " ", " ", ". ", "\n", "\n\n", "\n\n\n"]
    for seed in range(30):
        rng = random.Random(seed)
        text = "".join(
            rng.choice(words) + rng.choice(separators) for _ in range(rng.randint(20, 800))
        )

        chunks = split_documents(
            [document(text, file_name=file_name)], ChunkingConfig(size, size // 4)
        )

        assert_within_size(chunks, size)


@pytest.mark.parametrize(
    "text",
    ["palabra " * 900, "x" * 6000],
    ids=["frase sin puntuación", "palabra sin espacios"],
)
def test_texto_indivisible_se_corta_sin_perder_contenido(text):
    chunks = split_documents([document(text)], ChunkingConfig(64, 0))

    assert len(chunks) > 1
    assert_within_size(chunks, 64)
    rebuilt = "".join(chunk.text for chunk in chunks)
    assert rebuilt.replace(" ", "") == text.replace(" ", "")


def test_documento_corto_produce_un_solo_chunk():
    chunks = split_documents([document("Hola mundo.")], ChunkingConfig())

    assert [chunk.text for chunk in chunks] == ["Hola mundo."]


def test_documentos_sin_texto_no_producen_chunks():
    documents = [document(""), document("   "), document("\n\n\n\t"), document("Válido.")]

    chunks = split_documents(documents, ChunkingConfig())

    assert [chunk.text for chunk in chunks] == ["Válido."]


def test_nombre_que_no_cabe_en_el_tamano_es_un_error():
    long_name = "informe " * 30 + ".txt"

    with pytest.raises(ValueError):
        split_documents(
            [document(" ".join(sentences(5)), file_name=long_name)], ChunkingConfig(20, 0)
        )


def test_no_modifica_el_documento_de_entrada():
    original = document(" ".join(sentences(60)), file_path="/tmp/nota.txt")
    before = original.model_dump()

    first = split_documents([original], ChunkingConfig(128, 20))
    second = split_documents([original], ChunkingConfig(128, 20))

    assert original.model_dump() == before
    assert [chunk.text for chunk in first] == [chunk.text for chunk in second]


def test_chunks_consecutivos_comparten_frases_hasta_el_overlap():
    all_sentences = sentences(100)

    chunks = split_documents([document(" ".join(all_sentences))], ChunkingConfig(128, 50))

    assert len(chunks) > 2
    for shared in consecutive_shared(chunks):
        assert shared.startswith("Frase") and shared.endswith(".")
        assert 0 < count_tokens(shared) <= 50


@pytest.mark.parametrize(
    "text",
    [
        " ".join(("palabra " * 80 + f"fin {index}.") for index in range(30)),
        "\n\n\n".join(" ".join(sentences(10, f"P{index}")) for index in range(20)),
    ],
    ids=["frases largas", "párrafos separados por dos líneas en blanco"],
)
def test_overlap_puede_ser_cero_pero_nunca_mayor_que_el_configurado(text):
    chunks = split_documents([document(text)], ChunkingConfig(512, 50))

    assert len(chunks) > 1
    assert all(count_tokens(shared) <= 50 for shared in consecutive_shared(chunks))


@pytest.mark.parametrize("size, overlap", [(128, 122), (512, 506)])
def test_overlap_en_el_limite_divide_sin_error(size, overlap):
    chunks = split_documents(
        [document(" ".join(sentences(200)))], ChunkingConfig(size, overlap)
    )

    assert_within_size(chunks, size)


def test_el_overlap_no_cruza_documentos():
    documents = [
        document(" ".join(sentences(40, "Alfa"))),
        document(" ".join(sentences(40, "Beta"))),
    ]

    chunks = split_documents(documents, ChunkingConfig(128, 50))

    assert not any("Alfa" in chunk.text and "Beta" in chunk.text for chunk in chunks)


def test_overlap_cero_no_repite_texto():
    all_sentences = sentences(100)

    chunks = split_documents([document(" ".join(all_sentences))], ChunkingConfig(128, 0))

    for sentence in all_sentences:
        assert sum(sentence in chunk.text for chunk in chunks) == 1


def test_cada_chunk_conserva_archivo_y_documento_de_origen():
    first = document(" ".join(sentences(60, "Alfa")), file_name="a.txt")
    second = document(" ".join(sentences(60, "Beta")), file_name="b.csv")

    chunks = split_documents([first, second], ChunkingConfig(128, 20))

    origins = [(chunk.metadata["file_name"], chunk.ref_doc_id) for chunk in chunks]
    count_first = origins.count(("a.txt", first.doc_id))
    assert count_first > 1
    assert origins == [("a.txt", first.doc_id)] * count_first + [
        ("b.csv", second.doc_id)
    ] * (len(chunks) - count_first)


def test_conserva_todos_los_metadatos_aunque_se_repita_el_nombre():
    documents = [
        document("Uno.", file_path="uno/nota.txt"),
        document("Dos.", file_path="dos/nota.txt"),
        *[document(f"Página {page}.", page_label=str(page)) for page in (1, 2, 3)],
    ]

    chunks = split_documents(documents, ChunkingConfig())

    assert [chunk.metadata for chunk in chunks] == [d.metadata for d in documents]
    assert [chunk.ref_doc_id for chunk in chunks] == [d.doc_id for d in documents]


@pytest.mark.parametrize("mode", [MetadataMode.EMBED, MetadataMode.LLM])
def test_solo_el_nombre_de_archivo_sale_hacia_openai(mode):
    source = document(
        "Texto.", file_path=r"C:\Users\persona\data\nota.txt", page_label="7"
    )

    [chunk] = split_documents([source], ChunkingConfig())

    assert chunk.get_content(mode) == "file_name: nota.txt\n\nTexto."


@pytest.mark.parametrize("source", ["entorno", "dotenv"])
def test_sin_config_usa_las_variables(monkeypatch, tmp_path, source):
    from dotenv import load_dotenv

    env_file = tmp_path / ".env"
    monkeypatch.setattr(config_module, "load_dotenv", lambda: load_dotenv(env_file))
    for name, value in (("CHUNK_SIZE", "128"), ("CHUNK_OVERLAP", "20")):
        monkeypatch.setenv(name, value)
        if source == "dotenv":
            monkeypatch.delenv(name)
    if source == "dotenv":
        env_file.write_text("CHUNK_SIZE=128\nCHUNK_OVERLAP=20\n", encoding="utf-8")

    chunks = split_documents([document(" ".join(sentences(100)))])

    assert len(chunks) > 2
    assert_within_size(chunks, 128)
    assert all(count_tokens(shared) <= 20 for shared in consecutive_shared(chunks))


@pytest.mark.parametrize("size, overlap", [(64, 0), (128, 20), (512, 50)])
@pytest.mark.parametrize(
    "line",
    ["{i}\n", "{i}.\n", "Punto {i}.\n\n", "Línea {i} del archivo.\r\n", "def f{i}(x):\n    return x\n"],
    ids=["índice numerado", "numeración", "párrafos cortos", "saltos de Windows", "código"],
)
def test_el_texto_con_saltos_reemplazados_tampoco_supera_el_tamano(line, size, overlap):
    text = "".join(line.format(i=i) for i in range(900))

    chunks = split_documents([document(text)], ChunkingConfig(size, overlap))

    assert_within_size(chunks, size)


@pytest.mark.parametrize("unit", ["7 1.\n\n", "7 I. \n", "7\n1. \n"])
def test_vuelve_a_dividir_si_el_texto_unido_mide_mas_que_sus_partes(unit):
    chunks = split_documents([document(unit * 400)], ChunkingConfig(128, 0))

    assert_within_size(chunks, 128)
    assert " ".join(c.text for c in chunks).split() == (unit * 400).split()


@pytest.mark.parametrize("size, overlap", [(128, 20), (512, 50)])
def test_el_overlap_tampoco_se_supera_en_el_texto_enviado(size, overlap):
    text = "".join(f"Punto {i}.\n\n" for i in range(900))

    chunks = split_documents([document(text)], ChunkingConfig(size, overlap))

    for shared in consecutive_shared(chunks):
        assert 0 < count_tokens(shared.replace("\n", " ")) <= overlap
