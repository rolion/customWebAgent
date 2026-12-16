import socket

import pytest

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
