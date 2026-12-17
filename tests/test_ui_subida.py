"""El panel de subida: mensajes y conexión con la función que sube."""

import logging

import gradio as gr
import pytest

from src.webagent.fake_engine import ask as motor_falso
from src.webagent.ui import MENSAJE_ERROR_DE_SUBIDA, build_ui, subir_archivos
from src.webagent.uploads import Status, UploadResult


def mensaje(result):
    _, texto = subir_archivos(["ruta"], lambda paths: [result], 10)
    return texto


@pytest.mark.parametrize(
    "result, esperado",
    [
        (UploadResult("a.pdf", Status.INDEXED, stored_as="a.pdf"), "✅ `a.pdf`: indexado."),
        (
            UploadResult("a.pdf", Status.INDEXED, stored_as="a (2).pdf"),
            "✅ `a.pdf`: indexado como `a (2).pdf`, porque ya había otro archivo con ese nombre.",
        ),
        (
            UploadResult(".env", Status.INVALID_NAME),
            "❌ `.env`: el nombre del archivo no es válido.",
        ),
        (
            UploadResult("foto.png", Status.UNSUPPORTED),
            "❌ `foto.png`: formato no soportado. Usa PDF, TXT, DOCX o CSV.",
        ),
        (UploadResult("a.pdf", Status.TOO_LARGE), "❌ `a.pdf`: supera el límite de 10 MB."),
        (
            UploadResult("b.pdf", Status.DUPLICATE, duplicate_of="a.pdf"),
            "❌ `b.pdf`: ya está en tus documentos como `a.pdf`.",
        ),
        (
            UploadResult("a.pdf", Status.NO_TEXT),
            "❌ `a.pdf`: no se pudo leer texto del archivo.",
        ),
        (
            UploadResult("a.pdf", Status.FAILED),
            "❌ `a.pdf`: no se pudo indexar. Inténtalo de nuevo en unos momentos.",
        ),
    ],
    ids=lambda value: value.status.name if isinstance(value, UploadResult) else "",
)
def test_cada_resultado_tiene_su_mensaje(result, esperado):
    assert mensaje(result) == f"- {esperado}"


def test_una_linea_por_archivo_y_el_componente_queda_vacio():
    results = [UploadResult(n, Status.FAILED) for n in ("a.txt", "b.txt")]

    componente, texto = subir_archivos(["a", "b"], lambda paths: results, 10)

    assert componente is None
    assert len(texto.splitlines()) == 2


def test_un_nombre_con_markdown_se_muestra_literal():
    name = "a`[x](y)` <b>**c**\n.txt"

    texto = mensaje(UploadResult(name, Status.UNSUPPORTED))

    assert "``a`[x](y)` <b>**c** .txt``" in texto
    assert len(texto.splitlines()) == 1


@pytest.mark.parametrize("rutas", [None, []])
def test_sin_archivos_no_se_sube_nada(rutas):
    def no_llamar(paths):
        raise AssertionError

    assert subir_archivos(rutas, no_llamar, 10) == (None, "")


def test_un_fallo_inesperado_muestra_un_aviso_sin_detalles(caplog):
    def falla(paths):
        raise RuntimeError("sk-secreta C:\\ruta")

    with caplog.at_level(logging.ERROR):
        assert subir_archivos(["a"], falla, 10) == (None, MENSAJE_ERROR_DE_SUBIDA)

    assert "sk-secreta" not in caplog.text


def bloques(demo, tipo):
    return [block for block in demo.blocks.values() if isinstance(block, tipo)]


def test_el_panel_admite_varios_archivos_e_indica_el_limite():
    demo = build_ui(motor_falso, lambda paths: [], 25)

    [archivos] = bloques(demo, gr.File)
    assert archivos.file_count == "multiple"
    assert bloques(demo, gr.Sidebar)
    assert any("25 MB" in str(block.value) for block in bloques(demo, gr.Markdown))
    [evento] = [f for f in demo.fns.values() if (archivos._id, "upload") in f.targets]
    assert evento.api_visibility == "private"


def test_sin_funcion_de_subida_no_hay_panel():
    assert bloques(build_ui(motor_falso), gr.File) == []
