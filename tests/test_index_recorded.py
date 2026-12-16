"""Búsqueda por similitud con respuestas reales de OpenAI grabadas, sin costo ni red.

Para volver a grabarlas (gasta crédito):
    pytest tests/test_index_recorded.py --record-mode=rewrite
"""

import pytest
from llama_index.embeddings.openai import OpenAIEmbedding

from src.webagent.config import ChunkingConfig, load_config
from src.webagent.embeddings import EMBEDDING_MODEL
from src.webagent.index import sync_index
from tests.document_factory import write_pdf
from tests.index_factory import write

# Textos inventados: la grabación guarda todo lo que se envía.
_TEXTS = {
    "cocina.txt": "La sopa de calabaza se sirve con semillas tostadas y un poco de crema.",
    "viajes.txt": "El tren nocturno sale de la estación central cada viernes a las diez.",
    "jardin.txt": "Los rosales se podan al final del invierno, antes de que broten.",
    "soporte.txt": "Para restablecer la impresora se mantiene pulsado el botón durante diez segundos.",
    "deporte.txt": "El equipo de remo entrena en el lago antes del amanecer.",
    "musica.txt": "El cuarteto ensaya los martes en la sala pequeña del conservatorio.",
    "finanzas.txt": "El presupuesto anual se revisa en marzo y se aprueba en abril.",
    "sub/niñez.txt": "La niña pequeña aprendió a montar en bicicleta junto al río Ñandú.",
}
_PDF_PAGES = ["The library opens at nine.", "The museum closes on Mondays.", "Bread is baked daily."]


@pytest.mark.vcr
@pytest.mark.parametrize(
    ("query", "file_name"),
    [
        ("mantiene pulsado el botón durante diez segundos", "soporte.txt"),
        ("aprendió a montar en bicicleta junto al río Ñandú", "niñez.txt"),
        ("The museum closes on Mondays.", "guia.pdf"),
    ],
    ids=["frase literal", "tildes en subcarpeta", "pagina intermedia"],
)
def test_una_frase_literal_devuelve_su_chunk_entre_los_tres_primeros(
    tmp_path, record_mode, query, file_name
):
    api_key = "sk-grabada" if record_mode == "none" else load_config().openai_api_key
    model = OpenAIEmbedding(model=EMBEDDING_MODEL, api_key=api_key)
    data_dir = tmp_path / "data"
    for name, text in _TEXTS.items():
        write(data_dir, name, text)
    write_pdf(data_dir / "guia.pdf", _PDF_PAGES)

    result = sync_index(data_dir, tmp_path / "chroma_db", model, ChunkingConfig())
    found = result.index.as_retriever(similarity_top_k=3).retrieve(query)

    assert any(
        query in item.node.get_content() and item.node.metadata["file_name"] == file_name
        for item in found
    )
