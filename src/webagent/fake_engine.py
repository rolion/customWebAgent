"""Motor de preguntas de mentira, para probar la interfaz sin red ni crédito."""


def ask(
    pregunta: str, turnos: list[tuple[str, str]] = (), idioma: str | None = None
) -> dict:
    if pregunta == "/error":
        raise RuntimeError("Error simulado por el motor falso")
    if pregunta == "/sinfuentes":
        return {
            "respuesta": "No lo sé: no encontré esa información en los documentos.",
            "fuentes": [],
        }
    return {
        "respuesta": "Esta es una respuesta de ejemplo.",
        "fuentes": ["manual.pdf", "notas.txt"],
    }
