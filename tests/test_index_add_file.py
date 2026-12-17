"""Indexar un solo archivo sobre un índice ya sincronizado."""


import pytest

from src.webagent import index as index_module
from src.webagent.index import NameTooLongError, add_file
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
def carpetas(tmp_path):
    data_dir, index_dir = tmp_path / "data", tmp_path / "chroma_db"
    write(data_dir, "a.txt", text_about("gatos"))
    write(data_dir, "b.txt", text_about("perros"))
    sync(data_dir, index_dir)
    return data_dir, index_dir


def anadir(path, data_dir, index_dir, model=None):
    return add_file(path, data_dir, index_dir, model or FakeEmbedding(), CHUNKING)


def test_solo_embebe_el_archivo_nuevo_y_no_toca_lo_demas(carpetas):
    data_dir, index_dir = carpetas
    antes = stored(index_dir)
    model = FakeEmbedding()
    nuevo = write(data_dir, "c.txt", text_about("loros"))

    added = anadir(nuevo, data_dir, index_dir, model)

    despues = stored(index_dir)
    assert added == len(model.texts) == len(despues) - len(antes) > 1
    assert all("loros" in text for text in model.texts)
    assert {chunk_id: despues[chunk_id] for chunk_id in antes} == antes


def test_no_incorpora_los_cambios_hechos_a_mano(carpetas):
    data_dir, index_dir = carpetas
    antes = stored(index_dir)
    write(data_dir, "a_mano.txt", text_about("ranas"))
    (data_dir / "b.txt").unlink()
    model = FakeEmbedding()

    anadir(write(data_dir, "c.txt", text_about("loros")), data_dir, index_dir, model)

    assert not any("ranas" in text for text in model.texts)
    assert antes.items() <= stored(index_dir).items()


def test_un_archivo_sin_texto_no_anade_nada(carpetas):
    data_dir, index_dir = carpetas
    antes = stored(index_dir)

    assert anadir(write(data_dir, "vacio.txt", "  \n "), data_dir, index_dir) == 0
    assert stored(index_dir) == antes


def test_la_sincronizacion_posterior_reutiliza_lo_anadido(carpetas, tmp_path):
    data_dir, index_dir = carpetas
    anadir(write(data_dir, "c (2).txt", text_about("loros")), data_dir, index_dir)
    model = FakeEmbedding()

    result = sync(data_dir, index_dir, model)

    assert (result.added, result.removed, model.batches) == (0, 0, [])


def test_el_indice_que_ya_usa_el_motor_ve_lo_anadido(carpetas):
    data_dir, index_dir = carpetas
    index = sync(data_dir, index_dir).index

    anadir(write(data_dir, "c.txt", "El loro dice hola."), data_dir, index_dir)

    nodes = index.as_retriever(similarity_top_k=100).retrieve("loro")
    assert "c.txt" in {node.metadata["file_name"] for node in nodes}


def test_borra_los_restos_de_un_archivo_del_mismo_nombre(carpetas):
    data_dir, index_dir = carpetas
    otros = {i: v for i, v in stored(index_dir).items() if "perros" not in v[0]}
    (data_dir / "b.txt").unlink()

    anadir(write(data_dir, "b.txt", text_about("loros")), data_dir, index_dir)

    textos = [text for text, _ in stored(index_dir).values()]
    assert not any("perros" in text for text in textos)
    assert otros.items() <= stored(index_dir).items()


def test_un_fallo_del_modelo_no_modifica_el_indice(carpetas):
    data_dir, index_dir = carpetas
    antes = stored(index_dir)
    (data_dir / "b.txt").unlink()

    with pytest.raises(RuntimeError):
        anadir(
            write(data_dir, "b.txt", text_about("loros")),
            data_dir,
            index_dir,
            FakeEmbedding(fail_on_batch=1),
        )

    assert stored(index_dir) == antes


@pytest.mark.parametrize("error", [RuntimeError("disco"), BaseException("pánico de Chroma")])
def test_si_falla_un_lote_se_borra_lo_ya_escrito(carpetas, monkeypatch, error):
    data_dir, index_dir = carpetas
    antes = stored(index_dir)
    monkeypatch.setattr(index_module, "_max_batch_size", lambda client: 2)
    real_add = index_module.ChromaVectorStore.add
    lotes = []

    def add_que_falla(self, nodes, **kwargs):
        lotes.append(nodes)
        if len(lotes) == 2:
            raise error
        return real_add(self, nodes, **kwargs)

    monkeypatch.setattr(index_module.ChromaVectorStore, "add", add_que_falla)

    with pytest.raises(type(error)):
        anadir(write(data_dir, "c.txt", text_about("loros", 40)), data_dir, index_dir)

    assert stored(index_dir) == antes


def test_indexa_por_lotes_y_con_parrafos_repetidos(carpetas, monkeypatch):
    data_dir, index_dir = carpetas
    antes = len(stored(index_dir))
    monkeypatch.setattr(index_module, "_max_batch_size", lambda client: 2)
    texto = "\n\n\n".join([text_about("loros", 4)] * 8)

    added = anadir(write(data_dir, "c.txt", texto), data_dir, index_dir)

    assert added > 2
    assert len(stored(index_dir)) == antes + added


def test_un_nombre_que_no_cabe_en_un_chunk_se_distingue(carpetas):
    data_dir, index_dir = carpetas
    nombre = "-".join(["x"] * 60) + ".txt"

    with pytest.raises(NameTooLongError):
        anadir(write(data_dir, nombre, "Hola."), data_dir, index_dir)


_HALF_WRITTEN = """
import os, sys
from src.webagent import index
from tests.index_factory import CHUNKING, FakeEmbedding

index._max_batch_size = lambda client: 2
real_add = index.ChromaVectorStore.add
calls = []

def add(self, nodes, **kwargs):
    calls.append(1)
    if len(calls) == 2:
        os._exit(7)
    return real_add(self, nodes, **kwargs)

index.ChromaVectorStore.add = add
index.add_file(sys.argv[1], sys.argv[2], sys.argv[3], FakeEmbedding(), CHUNKING)
"""


def test_tras_cerrarse_a_mitad_la_sincronizacion_completa_lo_que_falta(carpetas):
    data_dir, index_dir = carpetas
    antes = len(stored(index_dir))
    nuevo = write(data_dir, "c.txt", text_about("loros", 40))

    assert run_python(_HALF_WRITTEN, nuevo, data_dir, index_dir).returncode == 7
    result = sync(data_dir, index_dir)

    # Los dos chunks del primer lote se reutilizan; solo se embeben los demás.
    assert result.added > 0 and result.removed == 0
    assert result.reused == antes + 2
    assert len(stored(index_dir)) == result.reused + result.added
