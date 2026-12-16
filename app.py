import sys

import gradio as gr

from src.webagent.config import ConfigError, load_config
from src.webagent.fake_engine import ask  # cambiar esta línea para usar el motor real
from src.webagent.ui import build_ui


def main() -> None:
    try:
        load_config()
    except ConfigError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)

    build_ui(ask).launch(server_name="127.0.0.1", share=False, theme=gr.themes.Soft())


if __name__ == "__main__":
    main()
