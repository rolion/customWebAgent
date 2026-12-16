import importlib
import socket
import sys
import zipfile
from pathlib import Path

import pypdf
import pypdf.errors
import pytest

import src.webagent
from src.webagent import documents as documents_module
from src.webagent.documents import load_documents
from tests.document_factory import write_docx, write_pdf


def write_text(path, text, encoding="utf-8"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode(encoding))
    return path


def write_one_of_each(folder):
    folder.mkdir(parents=True, exist_ok=True)
    write_pdf(folder / "a.pdf", ["frase del pdf"])
    write_text(folder / "b.txt", "frase del txt")
    write_docx(folder / "c.docx", ["frase del docx"])
    write_text(folder / "d.csv", "nombre,detalle\nuno,frase del csv\n")


def names(documents):
    return [document.metadata["file_name"] for document in documents]


def warnings_of(caplog):
    return [
        record.getMessage()
        for record in caplog.records
        if record.name == documents_module.__name__
    ]


def test_cp01_cp15_carga_los_cuatro_formatos_con_su_texto_y_nombre(tmp_path, caplog):
    write_one_of_each(tmp_path)

    documents = load_documents(tmp_path)

    assert names(documents) == ["a.pdf", "b.txt", "c.docx", "d.csv"]
    for document, phrase in zip(documents, ["pdf", "txt", "docx", "csv"]):
        assert f"frase del {phrase}" in document.text
        assert "%PDF" not in document.text and "PK" not in document.text
    assert warnings_of(caplog) == []


def test_cp02_utf8_con_bom_conserva_acentos(tmp_path):
    write_text(tmp_path / "a.txt", "canción año", "utf-8-sig")
    write_text(tmp_path / "b.csv", "país,señal\nPerú,sí\n", "utf-8-sig")

    text, table = [document.text for document in load_documents(tmp_path)]

    assert text == "canción año"
    assert table == "país, señal\nPerú, sí"


def test_cp06_no_necesita_api_key_ni_red(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("intento de conexión")

    write_one_of_each(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(socket.socket, "connect", fail)

    assert len(load_documents(tmp_path)) == 4


def test_cp07_orden_determinista_por_ruta(tmp_path):
    for relative in ["z.txt", "b/a.txt", "a.txt", "b.txt"]:
        write_text(tmp_path / relative, relative)

    first = [document.text for document in load_documents(tmp_path)]
    second = [document.text for document in load_documents(tmp_path)]

    assert first == second == ["a.txt", "b.txt", "b/a.txt", "z.txt"]


def test_cp08_cp09_extension_en_mayusculas(tmp_path, caplog):
    write_text(tmp_path / "NOTA.TXT", "nota en mayusculas")
    write_pdf(tmp_path / "A.PDF", ["pdf en mayusculas"])
    write_docx(tmp_path / "B.Docx", ["docx en mayusculas"])
    write_text(tmp_path / "C.CsV", "col\ncsv en mayusculas\n")

    documents = load_documents(tmp_path)

    assert names(documents) == ["A.PDF", "B.Docx", "C.CsV", "NOTA.TXT"]
    assert all("en mayusculas" in document.text for document in documents)
    assert warnings_of(caplog) == []


def test_cp10_cp11_incluye_subcarpetas_profundas(tmp_path, caplog):
    write_one_of_each(tmp_path / "a" / "b" / "c" / "d")
    write_text(tmp_path / "sub" / "nota.txt", "en sub")
    (tmp_path / "a" / "vacia").mkdir()

    assert len(load_documents(tmp_path)) == 5
    assert warnings_of(caplog) == []


def test_cp12_cp16_nombre_de_archivo_sin_ruta(tmp_path):
    write_text(tmp_path / "uno" / "nota.txt", "primera")
    write_text(tmp_path / "dos" / "nota.txt", "segunda")
    write_text(tmp_path / "informe año 1.v2.txt", "tercera")

    documents = load_documents(tmp_path)

    assert names(documents) == ["nota.txt", "informe año 1.v2.txt", "nota.txt"]
    assert [document.text for document in documents] == ["segunda", "tercera", "primera"]


def test_cp13_ocultos_no_aplica_a_los_ancestros(tmp_path):
    write_text(tmp_path / ".oculta" / "data" / "nota.txt", "visible")

    assert names(load_documents(tmp_path / ".oculta" / "data")) == ["nota.txt"]


def test_cp14_carpeta_con_nombre_de_archivo(tmp_path, caplog):
    write_text(tmp_path / "informe.pdf" / "nota.txt", "dentro")

    assert names(load_documents(tmp_path)) == ["nota.txt"]
    assert warnings_of(caplog) == []


@pytest.mark.parametrize(
    "files",
    [
        [],
        [".env", ".DS_Store", ".nota.txt", ".oculta/nota.txt", "sub/.x.pdf"],
    ],
    ids=["cp29-vacia", "cp30-solo-ocultos"],
)
def test_carpeta_sin_nada_visible_devuelve_lista_vacia(tmp_path, caplog, files):
    for relative in files:
        write_text(tmp_path / relative, "oculto")

    assert load_documents(tmp_path) == []
    assert warnings_of(caplog) == []


def test_cp31_no_carga_secretos_de_env(tmp_path, caplog):
    write_text(tmp_path / ".env", "OPENAI_API_KEY=sk-ficticia")
    write_text(tmp_path / "nota.txt", "publica")

    documents = load_documents(tmp_path)

    assert [document.text for document in documents] == ["publica"]
    assert "sk-ficticia" not in caplog.text


def test_cp32_solo_subcarpetas_vacias(tmp_path):
    (tmp_path / "a" / "b").mkdir(parents=True)

    assert load_documents(tmp_path) == []


@pytest.mark.parametrize("as_string", [False, True])
def test_cp33_ruta_inexistente(tmp_path, caplog, as_string):
    missing = tmp_path / "no-existe"

    assert load_documents(str(missing) if as_string else missing) == []
    assert len(warnings_of(caplog)) == 1
    assert not missing.exists()


def test_cp34_ruta_que_es_un_archivo(tmp_path, caplog):
    file = write_text(tmp_path / "nota.txt", "texto")

    assert load_documents(file) == []
    assert len(warnings_of(caplog)) == 1


def test_cp38_csv_incluye_encabezados(tmp_path):
    write_text(tmp_path / "precios.csv", "producto,precio\ncafé,10\nté,8\n")

    (document,) = load_documents(tmp_path)

    assert document.text == "producto, precio\ncafé, 10\nté, 8"


def assert_only_valid_loaded(folder, caplog, skipped_names):
    documents = load_documents(folder)

    assert [document.text for document in documents] == ["valido"]
    messages = warnings_of(caplog)
    assert len(messages) == len(skipped_names)
    for name in skipped_names:
        assert sum(name in message for message in messages) == 1, name


@pytest.fixture
def folder(tmp_path):
    write_text(tmp_path / "valido.txt", "valido")
    return tmp_path


def test_cp03_pdf_con_pagina_en_blanco(tmp_path, caplog):
    write_pdf(tmp_path / "a.pdf", ["uno", "", "tres"])

    documents = load_documents(tmp_path)

    assert [document.text for document in documents] == ["uno", "tres"]
    assert names(documents) == ["a.pdf", "a.pdf"]
    assert warnings_of(caplog) == []


def test_cp17_cp18_formatos_no_soportados(folder, caplog):
    unsupported = ["foto.png", "datos.xlsx", "leeme.md", "pagina.html", "LICENSE", "nota.txt.bak"]
    for name in unsupported:
        write_text(folder / name, "contenido de texto")
    write_text(folder / "~$doc.docx", "temporal de Word")

    assert_only_valid_loaded(folder, caplog, unsupported + ["~$doc.docx"])


def test_cp19_solo_no_soportados(tmp_path, caplog):
    write_text(tmp_path / "a.png", "x")
    write_text(tmp_path / "b.md", "x")

    assert load_documents(tmp_path) == []
    assert len(warnings_of(caplog)) == 2


def test_cp20_cp21_archivos_corruptos(folder, caplog):
    write_text(folder / "roto.pdf", "basura")
    write_text(folder / "roto.docx", "no es un zip")
    truncated = write_docx(folder / "truncado.docx", ["texto"])
    truncated.write_bytes(truncated.read_bytes()[:60])

    assert_only_valid_loaded(folder, caplog, ["roto.pdf", "roto.docx", "truncado.docx"])


def test_cp22_archivos_de_cero_bytes(folder, caplog):
    empty = ["v.txt", "v.pdf", "v.docx", "v.csv"]
    for name in empty:
        (folder / name).write_bytes(b"")

    assert_only_valid_loaded(folder, caplog, empty)


def test_cp23_archivos_sin_texto(folder, caplog):
    write_text(folder / "blanco.txt", "  \n\t\n ")
    write_docx(folder / "blanco.docx", [""])
    write_text(folder / "comas.csv", ",,,\n , \n")

    assert_only_valid_loaded(folder, caplog, ["blanco.txt", "blanco.docx", "comas.csv"])


def test_cp23_csv_solo_encabezado_se_carga(tmp_path, caplog):
    write_text(tmp_path / "a.csv", "producto,precio\n")

    assert [document.text for document in load_documents(tmp_path)] == ["producto, precio"]
    assert warnings_of(caplog) == []


def test_cp24_pdf_escaneado(folder, caplog):
    write_pdf(folder / "escaneado.pdf", [""])

    assert_only_valid_loaded(folder, caplog, ["escaneado.pdf"])


def test_cp25_no_utf8(folder, caplog):
    write_text(folder / "latin.txt", "canción año", "latin-1")
    write_text(folder / "latin.csv", "país,año\n", "latin-1")

    assert_only_valid_loaded(folder, caplog, ["latin.txt", "latin.csv"])


def test_cp26_pdf_con_contrasena(folder, caplog):
    protected = write_pdf(folder / "protegido.pdf", ["secreto"])
    writer = pypdf.PdfWriter(clone_from=protected)
    writer.encrypt("clave", algorithm="RC4-128")
    writer.write(protected)

    assert_only_valid_loaded(folder, caplog, ["protegido.pdf"])


def test_cp27_archivo_sin_permiso(folder, caplog, monkeypatch):
    write_text(folder / "sin-permiso.txt", "x")
    real_reader = documents_module.SimpleDirectoryReader

    def reader(input_files, **kwargs):
        if input_files[0].name == "sin-permiso.txt":
            raise PermissionError("acceso denegado")
        return real_reader(input_files=input_files, **kwargs)

    monkeypatch.setattr(documents_module, "SimpleDirectoryReader", reader)

    assert_only_valid_loaded(folder, caplog, ["sin-permiso.txt"])


@pytest.mark.parametrize("broken", ["0.pdf", "m.pdf", "z.pdf"])
def test_cp28_el_corrupto_no_corta_la_carga(tmp_path, caplog, broken):
    write_text(tmp_path / "sub" / "a.txt", "antes")
    write_text(tmp_path / "sub" / "n.txt", "despues")
    write_text(tmp_path / "sub" / broken, "basura")

    assert [document.text for document in load_documents(tmp_path)] == ["antes", "despues"]
    (message,) = warnings_of(caplog)
    assert broken in message


def test_cp04_un_import_error_al_leer_se_propaga(tmp_path, monkeypatch):
    def missing_library(*args, **kwargs):
        raise ImportError("docx2txt is required")

    write_docx(tmp_path / "a.docx", ["texto"])
    monkeypatch.setattr(documents_module.DocxReader, "load_data", missing_library)

    with pytest.raises(ImportError, match="docx2txt"):
        load_documents(tmp_path)


@pytest.mark.parametrize("library", ["llama_index.readers.file", "docx2txt", "pypdf"])
def test_cp05_falta_una_libreria_de_lectura(monkeypatch, library):
    monkeypatch.delitem(sys.modules, "src.webagent.documents")
    monkeypatch.setattr(src.webagent, "documents", documents_module)
    monkeypatch.setitem(sys.modules, library, None)

    with pytest.raises(ImportError):
        importlib.import_module("src.webagent.documents")


SAMPLE_NAMES = ["ejemplo.csv", "ejemplo.docx", "ejemplo.pdf", "ejemplo.txt"]


def assert_loads_the_samples(documents):
    # El PDF tiene dos páginas, así que produce dos documentos.
    expected = [
        ("ejemplo.csv", "Café espresso, 9"),
        ("ejemplo.docx", "Política de reservas"),
        ("ejemplo.pdf", "Manual de atención"),
        ("ejemplo.pdf", "Devoluciones"),
        ("ejemplo.txt", "¿Se admiten mascotas?"),
    ]

    # data/ puede tener además documentos propios.
    # Se filtra por ruta: un documento propio puede llamarse igual en una subcarpeta.
    sample_paths = {documents_module.DEFAULT_DATA_DIR / name for name in SAMPLE_NAMES}
    samples = [doc for doc in documents if Path(doc.metadata["file_path"]) in sample_paths]
    assert names(samples) == [name for name, _ in expected]
    for document, (_, phrase) in zip(samples, expected):
        assert phrase in document.text


def assert_no_warnings_about_samples(caplog):
    for message in warnings_of(caplog):
        assert not any(
            f"{documents_module.DEFAULT_DATA_DIR / name}:" in message for name in SAMPLE_NAMES
        ), message


@pytest.mark.integration
def test_cp35_carga_los_ejemplos_del_repositorio(caplog):
    assert_loads_the_samples(load_documents())
    assert_no_warnings_about_samples(caplog)


def test_cp36_la_carpeta_por_defecto_no_depende_del_directorio_actual(
    tmp_path, monkeypatch, caplog
):
    monkeypatch.chdir(tmp_path)

    assert_loads_the_samples(load_documents())
    assert_no_warnings_about_samples(caplog)


def test_cp37_hay_un_ejemplo_pequeno_y_anonimo_por_formato():
    files = [documents_module.DEFAULT_DATA_DIR / name for name in SAMPLE_NAMES]

    assert all(file.stat().st_size < 10_000 for file in files)
    assert pypdf.PdfReader(documents_module.DEFAULT_DATA_DIR / "ejemplo.pdf").metadata is None
    with zipfile.ZipFile(documents_module.DEFAULT_DATA_DIR / "ejemplo.docx") as docx:
        assert "docProps/core.xml" not in docx.namelist()


@pytest.mark.parametrize("error_type", [ImportError, pypdf.errors.DependencyError])
def test_cp04_una_libreria_ausente_al_leer_un_pdf_se_propaga(
    tmp_path, monkeypatch, error_type
):
    def missing_library(*args, **kwargs):
        raise error_type("falta una libreria")

    write_pdf(tmp_path / "a.pdf", ["texto"])
    monkeypatch.setattr(pypdf, "PdfReader", missing_library)

    with pytest.raises(error_type):
        load_documents(tmp_path)


def test_pdf_cifrado_con_aes_sin_contrasena_se_carga(tmp_path, caplog):
    protected = write_pdf(tmp_path / "permisos.pdf", ["solo lectura"])
    writer = pypdf.PdfWriter(clone_from=protected)
    writer.encrypt("", owner_password="dueno", algorithm="AES-256")
    writer.write(protected)

    assert [document.text for document in load_documents(tmp_path)] == ["solo lectura"]
    assert warnings_of(caplog) == []


def test_el_warning_de_un_pdf_danado_dice_la_causa(tmp_path, caplog):
    write_text(tmp_path / "roto.pdf", "basura")

    load_documents(tmp_path)

    (message,) = warnings_of(caplog)
    assert "PdfStreamError" in message and "RetryError" not in message


def test_csv_con_una_celda_muy_larga_se_carga(tmp_path):
    write_text(tmp_path / "largo.csv", "texto\n" + "a" * 200_000 + "\n")

    (document,) = load_documents(tmp_path)

    assert len(document.text) > 200_000


@pytest.mark.parametrize("name", ["latin.txt", "latin.csv"])
def test_el_warning_no_revela_el_contenido_del_archivo(tmp_path, caplog, name):
    write_text(tmp_path / name, "dato-confidencial año\n" * 1000, "latin-1")

    load_documents(tmp_path)

    (message,) = warnings_of(caplog)
    assert "UnicodeDecodeError" in message
    assert "dato-confidencial" not in message
