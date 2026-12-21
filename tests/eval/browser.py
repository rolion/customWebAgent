"""Levantar la UI y preguntar en ella como lo haría una persona."""

from contextlib import contextmanager

import gradio as gr

from src.webagent.language import SPANISH, launch_options
from src.webagent.ui import ESTILOS, build_ui

_TIMEOUT_MS = 90_000
_WAIT_FOR_REPLY = """([count, error]) => {
    const bots = [...document.querySelectorAll('[data-testid="bot"]')];
    return bots.length >= count || bots.some(bot => bot.innerText.trim() === error);
}"""


@contextmanager
def serve(motor):
    """La UI en un puerto libre de 127.0.0.1; se cierra aunque la prueba falle."""
    interface = build_ui(motor)
    try:
        # Las mismas opciones que app.py.
        interface.launch(
            server_name="127.0.0.1",
            share=False,
            theme=gr.themes.Soft(),
            css=ESTILOS,
            prevent_thread_lock=True,
            **launch_options(),
        )
        yield interface.local_url
    finally:
        interface.close()


def ask_in_ui(page, question: str) -> tuple[str, list[str]]:
    """Devuelve la respuesta y las citas que se ven en pantalla."""
    bots = page.get_by_test_id("bot")
    before = bots.count()
    textbox = page.get_by_placeholder("Escribe tu pregunta…")
    textbox.fill(question)
    textbox.press("Enter")
    # Cada respuesta son dos mensajes: el texto y sus fuentes. Un fallo es uno solo.
    page.wait_for_function(_WAIT_FOR_REPLY, arg=[before + 2, SPANISH.error], timeout=_TIMEOUT_MS)
    new = bots.all()[before:]
    assert len(new) == 2, f"La UI mostró un error: {new[-1].inner_text()}"
    answer, sources = new
    return answer.inner_text().strip(), [
        item.strip() for item in sources.locator("li").all_inner_texts()
    ]
