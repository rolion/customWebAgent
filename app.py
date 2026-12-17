import sys
from functools import partial

import gradio as gr

from src.webagent.config import (
    ConfigError,
    load_config,
    load_query_config,
    load_upload_config,
)
from src.webagent.documents import DEFAULT_DATA_DIR
from src.webagent.engine import Conversation, create_llm
from src.webagent.index import DEFAULT_INDEX_DIR, add_file, sync_index
from src.webagent.language import launch_options
from src.webagent.ui import ESTILOS, build_ui
from src.webagent.uploads import Uploader


def main() -> None:
    try:
        load_config()
        # Antes de indexar, que gasta crédito: un TOP_K inválido fallaría en cada pregunta.
        load_query_config()
        upload_config = load_upload_config()
        result = sync_index()
    except ConfigError as error:
        _exit_with(str(error))
    except KeyboardInterrupt:
        raise
    # BaseException: un índice dañado puede llegar como PanicException de Chroma.
    except BaseException as error:
        # Solo el tipo: el mensaje original puede traer la API key o texto de documentos.
        _exit_with(
            f"No se pudo actualizar el índice ({type(error).__name__}). Revisa la conexión, "
            f"tu cuenta de OpenAI y la carpeta del índice: {DEFAULT_INDEX_DIR}"
        )

    print(
        f"Índice actualizado: {result.added} añadidos, {result.reused} reutilizados, "
        f"{result.removed} borrados."
    )

    motor = _crear_motor(result.index, create_llm())
    interfaz = build_ui(motor, _crear_subida(upload_config.max_bytes), upload_config.max_mb)
    interfaz.launch(
        server_name="127.0.0.1",
        share=False,
        theme=gr.themes.Soft(),
        css=ESTILOS,
        **launch_options(),
    )


def _crear_motor(index, llm):
    def ask(pregunta: str, turnos: list[tuple[str, str]], idioma: str | None = None) -> dict:
        # Una conversación nueva por pregunta: la única memoria es lo que se ve en el chat.
        return Conversation(index, llm=llm, history=turnos, language=idioma).ask(pregunta)

    return ask


def _crear_subida(max_bytes: int):
    indexar = partial(add_file, data_dir=DEFAULT_DATA_DIR, index_dir=DEFAULT_INDEX_DIR)
    return Uploader(DEFAULT_DATA_DIR, max_bytes, indexar).upload


def _exit_with(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
