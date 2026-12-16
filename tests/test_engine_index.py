"""El motor sobre el índice Chroma real, con embeddings y LLM falsos."""

import shutil

import pytest

from src.webagent import config as config_module
from src.webagent.engine import Conversation
from tests.document_factory import write_pdf
from tests.engine_factory import FakeLLM
from tests.index_factory import FakeEmbedding, sync, write


@pytest.fixture(autouse=True)
def entorno_aislado(monkeypatch):
    monkeypatch.setattr(config_module, "load_dotenv", lambda: None)
    monkeypatch.delenv("TOP_K", raising=False)


def ask(data_dir, index_dir, llm, model=None, *questions):
    index = sync(data_dir, index_dir, model).index
    chat = Conversation(index, llm=llm, top_k=20, data_dir=data_dir)
    return [chat.ask(question) for question in questions or ["¿Qué hay?"]]


def test_la_ruta_y_la_pagina_sobreviven_a_chroma(tmp_path):
    data_dir = tmp_path / "data"
    write(data_dir, "menús/de hoy/café del día.txt", "El café cuesta 3.")
    write_pdf(data_dir / "guia.pdf", ["Primera pagina.", "Segunda pagina."])

    [result] = ask(data_dir, tmp_path / "chroma_db", FakeLLM())

    assert sorted(result["fuentes"]) == [
        "guia.pdf (p. 1)",
        "guia.pdf (p. 2)",
        "menús/de hoy/café del día.txt",
    ]


def test_un_indice_vacio_no_llama_al_llm(tmp_path):
    (tmp_path / "data").mkdir()
    llm = FakeLLM()

    [result] = ask(tmp_path / "data", tmp_path / "chroma_db", llm)

    assert result == {"respuesta": "No lo sé.", "fuentes": []}
    assert llm.calls == []


def test_al_llm_no_le_llegan_rutas_locales(tmp_path):
    data_dir = tmp_path / "data"
    write(data_dir, "privado/secreto/nota.txt", "El café cuesta 3.")
    llm, model = FakeLLM("Tres.", "¿Precio del café?", "Tres."), FakeEmbedding()

    ask(data_dir, tmp_path / "chroma_db", llm, model, "¿Cuánto cuesta?", "¿Y eso?")

    sent = "\n".join(llm.prompt(call) for call in range(len(llm.calls))) + "\n".join(model.queries)
    for private in [str(tmp_path), tmp_path.as_posix(), "privado", "secreto", "file_path"]:
        assert private not in sent


def test_tras_mover_el_proyecto_no_se_muestran_rutas_absolutas(tmp_path):
    before, after = tmp_path / "antes", tmp_path / "despues"
    write(before / "data", "a/nota.txt", "Uno.")
    write(before / "data", "b/nota.txt", "Dos.")
    sync(before / "data", before / "chroma_db")
    shutil.copytree(before, after)

    [result] = ask(after / "data", after / "chroma_db", FakeLLM())

    assert result["fuentes"] == ["nota.txt"]


def test_preguntar_no_vuelve_a_indexar(tmp_path):
    data_dir, model = tmp_path / "data", FakeEmbedding()
    write(data_dir, "a.txt", "Uno.")
    chat = Conversation(sync(data_dir, tmp_path / "chroma_db", model).index, llm=FakeLLM())
    write(data_dir, "b.txt", "Dos.")

    chat.ask("¿Qué hay?")
    chat.ask("¿Qué hay?")

    assert len(model.texts) == 1
    assert len(chat._history) == 2 and len(chat._llm.calls) == 3


def test_con_el_indice_vacio_una_repregunta_solo_reformula(tmp_path):
    (tmp_path / "data").mkdir()
    llm = FakeLLM()

    results = ask(tmp_path / "data", tmp_path / "chroma_db", llm, None, "primera", "segunda")

    assert results[1] == {"respuesta": "No lo sé.", "fuentes": []}
    assert len(llm.calls) == 1


def test_un_top_k_descomunal_usa_los_chunks_que_haya(tmp_path):
    write(tmp_path / "data", "a.txt", "Uno.")
    index = sync(tmp_path / "data", tmp_path / "chroma_db").index
    chat = Conversation(index, llm=FakeLLM("Uno."), top_k=10**12, data_dir=tmp_path / "data")

    assert chat.ask("¿Qué hay?")["fuentes"] == ["a.txt"]
