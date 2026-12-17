"""Los textos propios de la interfaz salen en el idioma elegido."""

from types import SimpleNamespace

import gradio as gr
import pytest

from src.webagent.fake_engine import ask as motor_falso
from src.webagent.interface_texts import SPANISH_TEXTS, TEXTS
from src.webagent.language import HEAD, HEADER, LANGUAGES, TRIGGER_ID
from src.webagent.ui import build_ui, subir_archivos
from src.webagent.uploads import Status, UploadResult

_INGLES = TEXTS["en"]


def peticion(codigo=None):
    return SimpleNamespace(headers={HEADER: codigo} if codigo else {})


def evento(demo, nombre):
    [encontrado] = [f for f in demo.fns.values() if getattr(f.fn, "__name__", None) == nombre]
    return encontrado


def test_hay_textos_para_cada_idioma_del_selector():
    assert TEXTS.keys() == LANGUAGES.keys()
    assert TEXTS["es"] == SPANISH_TEXTS


@pytest.mark.parametrize("codigo", TEXTS)
def test_cada_idioma_tiene_todos_sus_textos_con_sus_huecos(codigo):
    textos = TEXTS[codigo]

    assert all(textos)
    assert "7" in textos.documents_help.format(limit_mb=7)
    assert "7" in textos.too_large.format(limit_mb=7)
    assert "a.pdf" in textos.indexed_as.format(stored_as="a.pdf")
    assert "a.pdf" in textos.duplicate.format(existing="a.pdf")


@pytest.mark.parametrize("estado", Status)
def test_cada_resultado_de_subida_sale_en_el_idioma_elegido(estado):
    resultado = UploadResult("b.pdf", estado, stored_as="b (2).pdf", duplicate_of="a.pdf")
    huecos = {"limit_mb": 10, "existing": "`a.pdf`", "stored_as": "`b (2).pdf`"}
    campo = {Status.INDEXED: "indexed_as"}.get(estado, estado.name.lower())

    _, texto = subir_archivos(["ruta"], lambda _: [resultado], 10, "en")

    assert texto.endswith(f"`b.pdf`: {getattr(_INGLES, campo).format(**huecos)}")


def test_el_fallo_de_la_subida_sale_en_el_idioma_elegido():
    def falla(_):
        raise RuntimeError

    assert subir_archivos(["ruta"], falla, 10, "en") == (None, _INGLES.upload_error)


def test_el_evento_de_subida_usa_el_idioma_de_la_peticion():
    demo = build_ui(motor_falso, lambda _: [UploadResult("a.png", Status.UNSUPPORTED)])

    _, texto = evento(demo, "al_subir").fn(["ruta"], peticion("en"))

    assert texto == f"- ❌ `a.png`: {_INGLES.unsupported}"


def test_al_elegir_idioma_se_traducen_el_chat_y_el_panel():
    demo = build_ui(motor_falso, lambda _: [], 25)
    traducir = evento(demo, "traducir")

    cambios = traducir.fn(peticion("en"))

    assert len(cambios) == len(traducir.outputs)
    assert cambios == [
        gr.update(placeholder=_INGLES.chat_placeholder),
        gr.update(label=_INGLES.question_label, placeholder=_INGLES.question_placeholder),
        gr.update(label="Documents"),
        gr.update(value="### Documents\nPDF, TXT, DOCX or CSV, up to 25 MB each."),
        gr.update(label=_INGLES.upload_label),
    ]


def test_sin_panel_solo_se_traduce_el_chat():
    traducir = evento(build_ui(motor_falso), "traducir")

    assert len(traducir.fn(peticion("en"))) == len(traducir.outputs) == 2


@pytest.mark.parametrize("codigo, idioma", [(None, "es"), ("en", "en")])
def test_el_texto_de_ayuda_se_repone_en_el_idioma_de_la_peticion(codigo, idioma):
    reponer = evento(build_ui(motor_falso), "reponer")

    esperado = gr.update(placeholder=TEXTS[idioma].question_placeholder)
    assert reponer.fn(peticion(codigo)) == esperado


def test_el_script_pulsa_el_boton_oculto_al_elegir_idioma():
    demo = build_ui(motor_falso)

    assert TRIGGER_ID in {b.elem_id for b in demo.blocks.values() if isinstance(b, gr.Button)}
    assert f'document.getElementById("{TRIGGER_ID}")?.click();' in HEAD
