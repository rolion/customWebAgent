"""Preguntas reales sobre los documentos de ejemplo (gasta crédito)."""

import shutil

import pytest

from src.webagent.documents import DEFAULT_DATA_DIR
from src.webagent.engine import Conversation
from src.webagent.index import sync_index

pytestmark = pytest.mark.integration

# Solo los ejemplos versionados: nunca documentos propios que haya en `data/`.
_EXAMPLES = ["ejemplo.csv", "ejemplo.docx", "ejemplo.pdf", "ejemplo.txt"]


@pytest.fixture(scope="module")
def indexed_examples(tmp_path_factory):
    folder = tmp_path_factory.mktemp("consulta")
    data_dir = folder / "data"
    data_dir.mkdir()
    for name in _EXAMPLES:
        shutil.copy(DEFAULT_DATA_DIR / name, data_dir / name)
    return sync_index(data_dir, folder / "chroma_db").index, data_dir


@pytest.fixture
def chat(indexed_examples):
    index, data_dir = indexed_examples
    return Conversation(index, data_dir=data_dir)


def test_responde_con_el_dato_de_los_documentos_y_su_fuente(chat):
    result = chat.ask("¿Cuánto cuesta el capuchino?")

    assert "14" in result["respuesta"]
    assert "ejemplo.csv" in result["fuentes"]


def test_entiende_una_repregunta(chat):
    chat.ask("¿Se admiten mascotas?")

    result = chat.ask("¿Dónde?")

    assert "terraza" in result["respuesta"].lower()
    assert "ejemplo.txt" in result["fuentes"]


@pytest.mark.parametrize(
    "question", ["¿Cuál es la capital de Australia?", "¿Cuánto cuesta el té verde?"]
)
def test_dice_no_lo_se_si_los_documentos_no_lo_dicen(chat, question):
    assert chat.ask(question) == {"respuesta": "No lo sé.", "fuentes": []}
