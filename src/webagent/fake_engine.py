"""Motor de preguntas de mentira, mientras no exista el real."""


def ask(pregunta: str) -> dict:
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
