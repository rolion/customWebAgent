"""Reglas de subida: validar, guardar, indexar y deshacer."""

import logging
import threading
from functools import partial

import pytest

from src.webagent import uploads as uploads_module
from src.webagent.index import add_file
from src.webagent.uploads import Status, Uploader
from tests.document_factory import write_docx, write_pdf
from tests.index_factory import CHUNKING, FakeEmbedding, stored, text_about, write

MB = 1_048_576


class Entorno:
    """Carpetas temporales, índice real de Chroma y modelo falso."""

    def __init__(self, root, max_bytes=MB):
        self.data = root / "data"
        self.index = root / "chroma_db"
        self.origen = root / "origen"
        self.data.mkdir()
        self.model = FakeEmbedding()
        indexar = partial(
            add_file,
            data_dir=self.data,
            index_dir=self.index,
            embed_model=self.model,
            chunking=CHUNKING,
        )
        self.uploader = Uploader(self.data, max_bytes, indexar)

    def archivo(self, name, content="Hola mundo.", folder="1"):
        path = self.origen / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return path

    def subir(self, *paths):
        return self.uploader.upload([str(path) for path in paths])

    def archivos(self):
        return sorted(p.relative_to(self.data).as_posix() for p in self.data.rglob("*"))

    def vectores(self):
        return stored(self.index) if self.index.exists() else {}


@pytest.fixture
def entorno(tmp_path):
    return Entorno(tmp_path)


def assert_sin_restos(entorno, archivos_antes, vectores_antes):
    assert entorno.archivos() == archivos_antes
    assert entorno.vectores() == vectores_antes


@pytest.mark.parametrize("name", ["a.txt", "A.PDF", "b.Txt", "c.DOCX", "d.CsV", "informe año (1) #2 & más.txt"])
def test_guarda_e_indexa_cada_formato(entorno, name):
    path = entorno.archivo(name)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        write_pdf(path, ["El dato es 42."])
    elif suffix == ".docx":
        write_docx(path, ["El dato es 42."])

    [result] = entorno.subir(path)

    assert (result.name, result.status, result.stored_as) == (name, Status.INDEXED, name)
    assert (entorno.data / name).read_bytes() == path.read_bytes()
    assert entorno.vectores()


def test_un_txt_con_bom_se_acepta(entorno):
    [result] = entorno.subir(entorno.archivo("bom.txt", "﻿Canción.".encode()))

    assert result.status is Status.INDEXED


@pytest.mark.parametrize("name", [".env", ".notas.txt", ".txt", "..txt", "CON.txt", "nul.csv"])
def test_rechaza_un_nombre_no_valido(entorno, name):
    [result] = entorno.subir(entorno.origen / name)

    assert result.status is Status.INVALID_NAME
    assert_sin_restos(entorno, [], {})


@pytest.mark.parametrize("source", ["..\\..\\x.txt", "../../x.txt", "C:x.txt"])
def test_de_una_ruta_solo_usa_el_nombre(entorno, source):
    [result] = entorno.subir(source)

    assert result.name == "x.txt"


def test_una_ruta_con_saltos_de_carpeta_acaba_dentro_de_data(entorno, tmp_path):
    entorno.archivo("x.txt")
    source = f"{entorno.origen}/1/../1/x.txt"

    [result] = entorno.subir(source)

    assert result.stored_as == "x.txt"
    assert entorno.archivos() == ["x.txt"]
    assert not (tmp_path / "x.txt").exists()


def test_un_nombre_que_gradio_no_pudo_guardar_por_largo_no_es_valido(entorno):
    """Con rutas de 260 o más, Windows impide a Gradio crear el temporal que anuncia."""
    source = entorno.origen / ("c" * 100) / ("x" * 190 + ".txt")

    [result] = entorno.subir(source)

    assert result.status is Status.INVALID_NAME


def test_un_nombre_demasiado_largo_para_el_sistema_no_es_valido(entorno):
    [result] = entorno.subir(entorno.origen / ("x" * 260 + ".txt"))

    assert result.status is Status.INVALID_NAME


def test_un_nombre_que_no_cabe_en_un_chunk_no_es_valido(entorno):
    [result] = entorno.subir(entorno.archivo("-".join(["x"] * 60) + ".txt"))

    assert result.status is Status.INVALID_NAME
    assert entorno.archivos() == []


@pytest.mark.parametrize("name", ["foto.png", "datos.zip", "LEEME", "a.txt.exe", "a.doc"])
def test_rechaza_un_formato_no_soportado(entorno, name):
    [result] = entorno.subir(entorno.archivo(name))

    assert result.status is Status.UNSUPPORTED
    assert entorno.model.batches == []
    assert_sin_restos(entorno, [], {})


@pytest.mark.parametrize(
    "size, status",
    [(MB - 1, Status.INDEXED), (MB, Status.INDEXED), (MB + 1, Status.TOO_LARGE)],
)
def test_el_limite_de_tamano_es_inclusivo(tmp_path, size, status):
    entorno = Entorno(tmp_path)
    entorno.uploader = Uploader(entorno.data, MB, lambda path: 1)

    [result] = entorno.subir(entorno.archivo("a.txt", b"a" * size))

    assert result.status is status
    assert entorno.archivos() == (["a.txt"] if status is Status.INDEXED else [])


def test_el_limite_es_por_archivo(entorno):
    entorno.uploader = Uploader(entorno.data, MB, lambda path: 1)
    grandes = [entorno.archivo(name, name.encode() * 100_000) for name in ("a.txt", "b.txt")]

    assert [r.status for r in entorno.subir(*grandes)] == [Status.INDEXED] * 2


@pytest.mark.parametrize("existing", ["informe.txt", "sub/informe.txt"])
@pytest.mark.parametrize("new_name", ["otro.txt", "otro.csv"])
def test_rechaza_contenido_identico_con_otro_nombre(entorno, existing, new_name):
    write(entorno.data, existing, "Mismo contenido.")

    [result] = entorno.subir(entorno.archivo(new_name, "Mismo contenido."))

    assert (result.status, result.duplicate_of) == (Status.DUPLICATE, existing)
    assert entorno.model.batches == []


@pytest.mark.parametrize("hidden", [".oculto.txt", ".git/a.txt", "notas.md"])
def test_los_ocultos_y_no_soportados_no_cuentan_como_duplicados(entorno, hidden):
    write(entorno.data, hidden, "Mismo contenido.")

    [result] = entorno.subir(entorno.archivo("a.txt", "Mismo contenido."))

    assert result.status is Status.INDEXED


def test_un_byte_distinto_del_mismo_tamano_no_es_duplicado(entorno):
    write(entorno.data, "a.txt", "Contenido 1")

    [result] = entorno.subir(entorno.archivo("b.txt", "Contenido 2"))

    assert result.status is Status.INDEXED


def test_subir_dos_veces_no_duplica_vectores(entorno):
    path = entorno.archivo("a.txt", text_about("loros"))
    entorno.subir(path)
    antes, llamadas = entorno.vectores(), len(entorno.model.batches)

    results = entorno.subir(path) + entorno.subir(path)

    assert [(r.status, r.duplicate_of) for r in results] == [(Status.DUPLICATE, "a.txt")] * 2
    assert len(entorno.model.batches) == llamadas
    assert_sin_restos(entorno, ["a.txt"], antes)


@pytest.mark.parametrize("second", ["a.txt", "b.txt"])
def test_dos_iguales_en_la_misma_subida(entorno, second):
    first = entorno.archivo("a.txt")

    results = entorno.subir(first, entorno.archivo(second, folder="2"))

    assert [r.status for r in results] == [Status.INDEXED, Status.DUPLICATE]
    assert results[1].duplicate_of == "a.txt"


def test_mismo_nombre_con_otro_contenido_conserva_ambos(entorno):
    entorno.subir(entorno.archivo("informe.txt", "Versión uno."))
    antes = entorno.vectores()

    [result] = entorno.subir(entorno.archivo("informe.txt", "Versión dos.", folder="2"))

    assert (result.status, result.stored_as) == (Status.INDEXED, "informe (2).txt")
    assert (entorno.data / "informe.txt").read_text(encoding="utf-8") == "Versión uno."
    assert antes.items() <= entorno.vectores().items()
    assert len(entorno.vectores()) == len(antes) + 1


@pytest.mark.parametrize(
    "existing, expected",
    [
        (["informe.txt", "informe (2).txt"], "informe (3).txt"),
        (["informe.txt", "informe (3).txt"], "informe (2).txt"),
        (["sub/informe.txt"], "informe.txt"),
    ],
)
def test_usa_un_sufijo_libre(entorno, existing, expected):
    for number, name in enumerate(existing):
        write(entorno.data, name, f"Existente {number}.")

    [result] = entorno.subir(entorno.archivo("informe.txt", "Nuevo."))

    assert result.stored_as == expected


def test_no_sobrescribe_un_nombre_que_solo_difiere_en_mayusculas(entorno):
    write(entorno.data, "informe.txt", "Original.")

    [result] = entorno.subir(entorno.archivo("INFORME.TXT", "Nuevo."))

    assert result.stored_as == "INFORME (2).TXT"
    assert (entorno.data / "informe.txt").read_text(encoding="utf-8") == "Original."


@pytest.mark.parametrize(
    "name, content",
    [
        ("a.txt", b""),
        ("a.txt", b"  \n\n "),
        ("a.csv", b",,,\n,,,\n"),
        ("a.pdf", b"%PDF-1.4 truncado"),
        ("a.docx", b"PK\x03\x04 truncado"),
        ("a.pdf", b"\x00\x01\x02"),
        ("a.txt", "canción".encode("latin-1")),
        ("a.csv", "canción".encode("utf-16")),
    ],
)
def test_rechaza_un_archivo_sin_texto_legible(entorno, name, content):
    [result] = entorno.subir(entorno.archivo(name, content))

    assert result.status is Status.NO_TEXT
    assert entorno.model.batches == []
    assert entorno.archivos() == []


@pytest.mark.parametrize("name", ["a.pdf", "a.docx"])
def test_rechaza_un_documento_en_blanco(entorno, name):
    writer = write_pdf if name.endswith("pdf") else write_docx
    path = entorno.archivo(name)
    writer(path, [""])

    [result] = entorno.subir(path)

    assert result.status is Status.NO_TEXT


@pytest.mark.parametrize("order", [1, -1])
def test_cada_archivo_tiene_su_resultado(entorno, order):
    paths = [entorno.archivo("a.txt"), entorno.archivo("foto.png")][::order]

    results = entorno.subir(*paths)

    assert [r.name for r in results] == [p.name for p in paths]
    assert {r.status for r in results} == {Status.INDEXED, Status.UNSUPPORTED}


def test_un_fallo_no_afecta_a_los_demas(entorno):
    entorno.model.fail_on_batch = 2
    paths = [
        entorno.archivo("uno.txt", "Uno."),
        entorno.archivo("dos.txt", "Dos."),
        entorno.archivo("grande.txt", b"a" * (MB + 1)),
        entorno.archivo("roto.pdf", "no es un pdf"),
        entorno.archivo("tres.txt", "Tres."),
    ]

    results = entorno.subir(*paths)

    assert [r.status for r in results] == [
        Status.INDEXED,
        Status.FAILED,
        Status.TOO_LARGE,
        Status.NO_TEXT,
        Status.INDEXED,
    ]
    assert entorno.archivos() == ["tres.txt", "uno.txt"]


def test_admite_muchos_archivos(entorno):
    paths = [entorno.archivo(f"{n}.txt", f"Documento {n}.") for n in range(50)]

    assert {r.status for r in entorno.subir(*paths)} == {Status.INDEXED}


@pytest.mark.parametrize(
    "error", [TimeoutError("sk-secreta"), RuntimeError("sk-secreta"), BaseException("sk-secreta")]
)
def test_si_el_indexado_falla_no_quedan_restos_ni_secretos_en_el_log(entorno, error, caplog):
    def falla(path):
        raise error

    write(entorno.data, "informe.txt", "Original.")
    entorno.uploader = Uploader(entorno.data, MB, falla)

    with caplog.at_level(logging.DEBUG):
        [result] = entorno.subir(entorno.archivo("informe.txt", "TEXTO-SECRETO"))

    assert result.status is Status.FAILED
    assert entorno.archivos() == ["informe.txt"]
    assert "sk-secreta" not in caplog.text and "TEXTO-SECRETO" not in caplog.text


def test_tras_un_fallo_se_puede_reintentar(entorno):
    entorno.model.fail_on_batch = 1
    path = entorno.archivo("a.txt")

    results = entorno.subir(path) + entorno.subir(path)

    assert [(r.status, r.stored_as) for r in results] == [
        (Status.FAILED, None),
        (Status.INDEXED, "a.txt"),
    ]


def test_una_interrupcion_del_usuario_no_se_oculta_y_no_deja_la_copia(entorno):
    def interrumpe(path):
        raise KeyboardInterrupt

    entorno.uploader = Uploader(entorno.data, MB, interrumpe)

    with pytest.raises(KeyboardInterrupt):
        entorno.subir(entorno.archivo("a.txt"))

    assert entorno.archivos() == []


def test_una_copia_a_medias_se_borra(entorno, monkeypatch):
    def disco_lleno(source, target):
        target.write(b"parcial")
        raise OSError("disco lleno")

    monkeypatch.setattr(uploads_module.shutil, "copyfileobj", disco_lleno)

    [result] = entorno.subir(entorno.archivo("a.txt"))

    assert result.status is Status.FAILED
    assert_sin_restos(entorno, [], {})


@pytest.mark.parametrize(
    "contents, statuses",
    [
        (("Igual.", "Igual."), [Status.DUPLICATE, Status.INDEXED]),
        (("Uno.", "Dos."), [Status.INDEXED, Status.INDEXED]),
    ],
)
def test_dos_subidas_a_la_vez_no_se_pisan(entorno, contents, statuses):
    paths = [entorno.archivo("a.txt", text, folder=str(n)) for n, text in enumerate(contents)]
    results = []
    threads = [
        threading.Thread(target=lambda p=path: results.extend(entorno.subir(p))) for path in paths
    ]

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted((r.status for r in results), key=lambda s: s.name) == statuses
    assert len(entorno.vectores()) == len(entorno.archivos()) == statuses.count(Status.INDEXED)


@pytest.mark.parametrize(
    "max_path, status", [(1, Status.INVALID_NAME), (100_000, Status.FAILED)]
)
def test_un_destino_demasiado_largo_para_el_sistema_no_es_un_fallo_pasajero(
    entorno, monkeypatch, max_path, status
):
    path = entorno.archivo("a.txt")
    real_open = uploads_module.Path.open

    def open_que_falla(self, mode="r", *args, **kwargs):
        if mode == "xb":
            raise FileNotFoundError("ruta demasiado larga")
        return real_open(self, mode, *args, **kwargs)

    monkeypatch.setattr(uploads_module, "_MAX_PATH_LENGTH", max_path)
    monkeypatch.setattr(uploads_module.Path, "open", open_que_falla)

    [result] = entorno.subir(path)

    assert result.status is status
