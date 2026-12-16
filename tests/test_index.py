"""Índice persistente con Chroma real en disco, sin red ni costo."""

import logging
import os
import shutil

import pytest
from llama_index.core import MockEmbedding, Settings
from llama_index.core.schema import TextNode

from src.webagent import index as index_module
from src.webagent.chunking import split_documents
from src.webagent.config import ChunkingConfig
from src.webagent.documents import load_documents
from src.webagent.index import chunk_ids
from tests.document_factory import write_docx, write_pdf
from tests.index_factory import (
    CHUNKING,
    FakeEmbedding,
    run_python,
    stored,
    sync,
    text_about,
    write,
)


@pytest.fixture
def data_dir(tmp_path):
    path = tmp_path / "data"
    path.mkdir()
    return path


@pytest.fixture
def index_dir(tmp_path):
    return tmp_path / "chroma_db"


def chunks_of(data_dir, chunking=CHUNKING):
    return split_documents(load_documents(data_dir), chunking)


def counts(result):
    return result.added, result.reused, result.removed


def texts_of(state):
    return sorted(text for text, _ in state.values())


# --- primera indexación ---


def test_hay_un_vector_por_chunk_de_cada_formato(data_dir, index_dir):
    write(data_dir, "nota.txt", text_about("notas"))
    write(data_dir, "tabla.csv", "ciudad,país\nLima,Perú\n")
    write_docx(data_dir / "carta.docx", ["Una carta sobre el agente."])
    (data_dir / "sub").mkdir()
    write_pdf(data_dir / "sub" / "informe.pdf", ["Primera pagina.", "Segunda pagina."])

    result = sync(data_dir, index_dir)

    total = len(chunks_of(data_dir))
    state = stored(index_dir)
    assert counts(result) == (total, 0, 0)
    assert len(state) == total
    assert all(text and len(vector) == 1536 for text, vector in state.values())


def test_el_texto_repetido_no_se_fusiona(data_dir, index_dir):
    repeated = text_about("lo mismo")
    write(data_dir, "a/nota.txt", repeated)
    write(data_dir, "b/nota.txt", repeated)
    write_pdf(data_dir / "doble.pdf", ["Pagina igual.", "Pagina igual."])

    first = sync(data_dir, index_dir)
    second = sync(data_dir, index_dir)

    assert first.added == len(chunks_of(data_dir))
    assert counts(second) == (0, first.added, 0)


def test_admite_mas_vectores_que_el_maximo_por_operacion_de_chroma(
    data_dir, index_dir, monkeypatch
):
    # Se sustituye la división: con 6000 chunks reales la prueba tarda minutos.
    def six_thousand_chunks(documents, config):
        metadata = {"file_path": str(data_dir / "grande.txt")}
        return [TextNode(text=f"Fila {n}.", metadata=metadata) for n in range(total)]

    total = 6000
    monkeypatch.setattr(index_module, "split_documents", six_thousand_chunks)
    first = sync(data_dir, index_dir)
    second = sync(data_dir, index_dir)
    total = 0
    third = sync(data_dir, index_dir)

    assert counts(first) == (6000, 0, 0)
    assert counts(second) == (0, 6000, 0)
    assert counts(third) == (0, 0, 6000)


@pytest.mark.parametrize("missing", [False, True])
def test_sin_documentos_avisa_y_no_llama_al_modelo(data_dir, index_dir, caplog, missing):
    write(data_dir, ".oculto.txt", "secreto")
    write(data_dir, "imagen.png", "x")
    write(data_dir, "vacio.txt", "   ")
    if missing:
        shutil.rmtree(data_dir)
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)

    assert counts(result) == (0, 0, 0)
    assert model.batches == []
    assert "No hay documentos" in caplog.text
    assert result.index.as_retriever().retrieve("algo") == []


@pytest.mark.parametrize("remove_folder", [False, True])
def test_vaciar_los_datos_vacia_el_indice(data_dir, index_dir, remove_folder):
    write(data_dir, "a.txt", text_about("a"))
    first = sync(data_dir, index_dir)
    shutil.rmtree(data_dir)
    if not remove_folder:
        data_dir.mkdir()
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)

    assert counts(result) == (0, 0, first.added)
    assert stored(index_dir) == {}
    assert model.batches == []


def test_una_ruta_relativa_de_datos_no_cambia_los_identificadores(
    data_dir, index_dir, monkeypatch
):
    write(data_dir, "sub/a.txt", text_about("rutas"))
    first = sync(data_dir, index_dir)
    monkeypatch.chdir(data_dir.parent)

    result = sync("data", index_dir)

    assert counts(result) == (0, first.added, 0)


def test_los_identificadores_dependen_solo_de_lo_que_define_el_vector(tmp_path):
    def ids(root, name="a.txt", text="Hola mundo.", model="m", **metadata):
        path = write(root, name, text)
        os.utime(path, (metadata.get("mtime", 1), metadata.get("mtime", 1)))
        return chunk_ids(chunks_of(root), root, model)

    base = ids(tmp_path / "uno")

    assert ids(tmp_path / "uno") == base
    assert ids(tmp_path / "otro proyecto", mtime=1_000_000) == base
    assert ids(tmp_path / "dos", model="n") != base
    assert ids(tmp_path / "tres", name="b.txt") != base
    assert ids(tmp_path / "cuatro", text="Adiós mundo.") != base


def test_la_pagina_distingue_el_identificador(tmp_path):
    write_pdf(tmp_path / "a.pdf", ["Igual.", "Igual."])

    ids = chunk_ids(chunks_of(tmp_path), tmp_path, "m")

    assert len(set(ids)) == len(ids) == 2


# --- reutilizar, añadir y borrar ---

_SYNC_IN_NEW_PROCESS = """
import sys
from tests.index_factory import FakeEmbedding, sync

model = FakeEmbedding()
result = sync(sys.argv[1], sys.argv[2], model)
print(result.added, result.reused, result.removed, len(model.batches))
"""


def test_un_proceso_nuevo_carga_desde_disco_sin_llamar_al_modelo(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("discos"))
    first = sync(data_dir, index_dir)
    before = stored(index_dir)

    for _ in range(2):
        process = run_python(_SYNC_IN_NEW_PROCESS, data_dir, index_dir)
        assert process.returncode == 0, process.stderr
        assert process.stdout.split() == ["0", str(first.added), "0", "0"]

    assert stored(index_dir) == before


def test_cambiar_fechas_o_mover_la_carpeta_reutiliza_todo(tmp_path, data_dir, index_dir):
    path = write(data_dir, "sub/a.txt", text_about("fechas"))
    first = sync(data_dir, index_dir)

    os.utime(path, (1_000_000, 1_000_000))
    touched = sync(data_dir, index_dir)
    moved = sync(shutil.copytree(data_dir, tmp_path / "copia" / "data"), index_dir)

    assert counts(touched) == counts(moved) == (0, first.added, 0)


def test_anadir_un_archivo_solo_embebe_sus_chunks(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("gatos"))
    first = sync(data_dir, index_dir)
    write(data_dir, "b.txt", text_about("perros"))
    write(data_dir, "copia.txt", text_about("gatos"))
    write(data_dir, "vacio.txt", "")
    write(data_dir, "foto.png", "x")
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)

    total = len(chunks_of(data_dir))
    assert counts(result) == (total - first.added, first.added, 0)
    assert len(model.texts) == result.added
    assert all("b.txt" in text or "copia.txt" in text for text in model.texts)


def test_borrar_un_archivo_borra_solo_sus_vectores_sin_llamar_al_modelo(
    data_dir, index_dir
):
    write(data_dir, "a.txt", text_about("gatos"))
    write_pdf(data_dir / "b.pdf", ["Pagina uno.", "Pagina dos."])
    write(data_dir, "c/a.txt", text_about("gatos"))
    first = sync(data_dir, index_dir)
    (data_dir / "b.pdf").unlink()
    (data_dir / "c" / "a.txt").unlink()
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)

    remaining = len(chunks_of(data_dir))
    assert counts(result) == (0, remaining, first.added - remaining)
    assert len(stored(index_dir)) == remaining
    assert model.batches == []


def test_un_archivo_ilegible_pierde_sus_vectores_y_se_recupera(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("gatos"))
    path = write(data_dir, "b.txt", text_about("perros"))
    first = sync(data_dir, index_dir)
    original = path.read_bytes()

    path.write_bytes(b"\xff\xfe\xff")
    broken = sync(data_dir, index_dir)
    path.write_bytes(original)
    restored = sync(data_dir, index_dir)

    assert broken.removed > 0 and broken.added == 0
    assert counts(restored) == (broken.removed, broken.reused, 0)
    assert len(stored(index_dir)) == first.added


def test_modificar_un_archivo_no_deja_texto_antiguo(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("gatos", 30))
    sync(data_dir, index_dir)
    write(data_dir, "a.txt", text_about("gatos", 30).replace("20 trata", "20 duda"))
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)

    state = stored(index_dir)
    assert result.added == len(model.texts) > 0
    assert result.removed > 0 and result.reused > 0
    assert len(state) == len(chunks_of(data_dir))
    assert not any("La frase 20 trata" in text for text in texts_of(state))


@pytest.mark.parametrize("new_name", ["otro.txt", "sub/a.txt"])
def test_renombrar_o_mover_vuelve_a_embeber(data_dir, index_dir, new_name):
    path = write(data_dir, "a.txt", text_about("gatos"))
    first = sync(data_dir, index_dir)
    (data_dir / new_name).parent.mkdir(exist_ok=True)
    path.rename(data_dir / new_name)

    result = sync(data_dir, index_dir)

    assert counts(result) == (first.added, 0, first.added)


def test_cambiar_el_chunking_deja_solo_los_chunks_nuevos(data_dir, index_dir):
    write(data_dir, "largo.txt", text_about("gatos", 40))
    write(data_dir, "corto.txt", "Corto.")
    sync(data_dir, index_dir)
    smaller = ChunkingConfig(chunk_size=32, chunk_overlap=0)

    result = sync(data_dir, index_dir, chunking=smaller)

    assert len(stored(index_dir)) == len(chunks_of(data_dir, smaller))
    assert result.reused == 1
    assert result.added > 0 and result.removed > 0


def test_quitar_una_repeticion_borra_solo_el_vector_sobrante(data_dir, index_dir):
    block = text_about("eco", 4)
    write(data_dir, "a.txt", "\n\n\n".join([block] * 3))
    first = sync(data_dir, index_dir)
    write(data_dir, "a.txt", "\n\n\n".join([block] * 2))

    result = sync(data_dir, index_dir)

    assert len(stored(index_dir)) == len(chunks_of(data_dir)) < first.added
    assert result.added == 0 and result.removed > 0


# --- fallos ---


@pytest.mark.parametrize(
    "model",
    [FakeEmbedding(fail_on_batch=1), FakeEmbedding(vector_size=8)],
    ids=["la API falla", "otra dimensión"],
)
def test_si_el_modelo_falla_el_indice_no_cambia(data_dir, index_dir, model):
    write(data_dir, "a.txt", text_about("gatos"))
    write(data_dir, "b.txt", text_about("perros"))
    sync(data_dir, index_dir)
    before = stored(index_dir)
    (data_dir / "a.txt").unlink()
    write(data_dir, "b.txt", text_about("loros"))
    write(data_dir, "c.txt", text_about("peces"))

    with pytest.raises((RuntimeError, ValueError)):
        sync(data_dir, index_dir, model)

    assert stored(index_dir) == before


def test_si_falla_un_lote_posterior_no_se_escribe_ningun_vector(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("gatos", 200))
    model = FakeEmbedding(fail_on_batch=2)

    with pytest.raises(RuntimeError):
        sync(data_dir, index_dir, model)

    assert stored(index_dir) == {}


@pytest.mark.parametrize("operation", ["add", "delete"])
def test_un_fallo_al_escribir_no_pierde_vectores_y_se_completa_despues(
    data_dir, index_dir, monkeypatch, operation
):
    write(data_dir, "a.txt", text_about("gatos", 30))
    sync(data_dir, index_dir)
    before = stored(index_dir)
    write(data_dir, "a.txt", text_about("perros", 30))
    monkeypatch.setattr(index_module, "_max_batch_size", lambda client: 2)
    collection_class = index_module.chromadb.api.models.Collection.Collection
    original = getattr(collection_class, operation)
    calls = []

    def fail_on_second(self, *args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise OSError("disco lleno")
        return original(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(collection_class, operation, fail_on_second)
        with pytest.raises(OSError):
            sync(data_dir, index_dir)

    after_failure = stored(index_dir)
    if operation == "add":
        assert before.keys() <= after_failure.keys()
    else:
        # Se borra después de añadir: todo lo nuevo ya estaba guardado.
        new_ids = chunk_ids(chunks_of(data_dir), data_dir, FakeEmbedding().model_name)
        assert set(new_ids) <= after_failure.keys()
    sync(data_dir, index_dir)
    assert len(stored(index_dir)) == len(chunks_of(data_dir))
    assert not any("gatos" in text for text in texts_of(stored(index_dir)))


_DIE_BETWEEN_BATCHES = """
import os, sys
from src.webagent import index as index_module
from tests.index_factory import sync

index_module._max_batch_size = lambda client: 2
original = index_module.ChromaVectorStore.add
calls = []

def die_on_second(self, nodes, **kwargs):
    calls.append(1)
    if len(calls) == 2:
        os._exit(7)
    return original(self, nodes, **kwargs)

index_module.ChromaVectorStore.add = die_on_second
sync(sys.argv[1], sys.argv[2])
"""


def test_un_proceso_interrumpido_entre_lotes_se_completa_despues(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("gatos", 30))

    killed = run_python(_DIE_BETWEEN_BATCHES, data_dir, index_dir)
    result = sync(data_dir, index_dir)

    total = len(chunks_of(data_dir))
    assert killed.returncode == 7, killed.stderr
    assert counts(result) == (total - 2, 2, 0)
    assert len(stored(index_dir)) == total


def test_los_logs_no_muestran_el_contenido_de_los_documentos(data_dir, index_dir, caplog):
    caplog.set_level(logging.INFO)
    write(data_dir, "a.txt", "MARCA-SECRETA habla del agente.")
    sync(data_dir, index_dir)
    write(data_dir, "a.txt", "MARCA-SECRETA cambió.")

    with pytest.raises(RuntimeError):
        sync(data_dir, index_dir, FakeEmbedding(fail_on_batch=1))

    assert "MARCA-SECRETA" not in caplog.text


# --- consulta ---

_QUERY_IN_NEW_PROCESS = """
import socket, sys

attempts = []

def no_network(self, address):
    attempts.append(address)
    raise OSError("red bloqueada")

socket.socket.connect = no_network

from tests.index_factory import FakeEmbedding, sync

model = FakeEmbedding()
result = sync(sys.argv[1], sys.argv[2], model)
[best, *_] = result.index.as_retriever(similarity_top_k=3).retrieve(sys.argv[3])
assert best.node.metadata["file_name"] == "b.txt", best.node.metadata
assert best.score > 0.99, best.score
print(best.node.get_content(), len(model.batches), len(model.queries), len(attempts), sep="|")
"""


def test_un_indice_cargado_desde_disco_se_consulta_sin_red(data_dir, index_dir):
    write(data_dir, "a.txt", "Los gatos duermen.")
    write(data_dir, "b.txt", "Los loros hablan.")
    sync(data_dir, index_dir)
    # El modelo falso solo iguala textos idénticos: se consulta el texto embebido.
    query = "file_name: b.txt\n\nLos loros hablan."

    process = run_python(_QUERY_IN_NEW_PROCESS, data_dir, index_dir, query)

    assert process.returncode == 0, process.stderr
    assert process.stdout.strip() == "Los loros hablan.|0|1|0"


def test_la_consulta_usa_el_modelo_del_indexado_y_no_el_global(
    data_dir, index_dir, monkeypatch
):
    write(data_dir, "a.txt", "Los gatos duermen.")
    monkeypatch.setattr(Settings, "_embed_model", MockEmbedding(embed_dim=8))
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)
    result.index.as_retriever().retrieve("gatos")

    assert model.queries == ["gatos"]


def test_sin_indicar_modelo_crea_el_modelo_por_defecto(data_dir, index_dir, monkeypatch):
    model = FakeEmbedding()
    monkeypatch.setattr(index_module, "create_embed_model", lambda: model)
    write(data_dir, "a.txt", "Hola.")

    index_module.sync_index(data_dir, index_dir, chunking=CHUNKING)

    assert len(model.texts) == 1


def test_la_consulta_no_devuelve_texto_borrado(data_dir, index_dir):
    write(data_dir, "a.txt", text_about("gatos"))
    write(data_dir, "b.txt", text_about("perros"))
    sync(data_dir, index_dir)
    (data_dir / "a.txt").unlink()
    write(data_dir, "b.txt", text_about("loros"))

    result = sync(data_dir, index_dir)

    found = result.index.as_retriever(similarity_top_k=100).retrieve("frase")
    assert len(found) == len(chunks_of(data_dir))
    assert all("loros" in item.node.get_content() for item in found)
