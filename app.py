import sys

import gradio as gr

from src.webagent.config import ConfigError, load_config
from src.webagent.fake_engine import ask  # cambiar esta línea para usar el motor real
from src.webagent.index import DEFAULT_INDEX_DIR, sync_index
from src.webagent.ui import build_ui


def main() -> None:
    try:
        load_config()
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

    build_ui(ask).launch(server_name="127.0.0.1", share=False, theme=gr.themes.Soft())


def _exit_with(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
