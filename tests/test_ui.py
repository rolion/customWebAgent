import pytest
from markdown_it import MarkdownIt

from src.webagent.ui import (
    LIMITE_CARACTERES,
    MENSAJE_ERROR,
    MENSAJE_PREGUNTA_LARGA,
    MENSAJE_PREGUNTA_VACIA,
    responder,
)


class MotorDePrueba:
    """Registra las preguntas y devuelve (o lanza) los resultados en orden."""

    def __init__(self, *resultados):
        self.preguntas = []
        self._resultados = list(resultados) or [{"respuesta": "Hola", "fuentes": ["a.pdf"]}]

    def __call__(self, pregunta):
        self.preguntas.append(pregunta)
        indice = min(len(self.preguntas), len(self._resultados)) - 1
        resultado = self._resultados[indice]
        if isinstance(resultado, Exception):
            raise resultado
        return resultado


def resultado(respuesta="Hola", fuentes=("a.pdf",), **extra):
    return {"respuesta": respuesta, "fuentes": list(fuentes), **extra}


def test_muestra_la_respuesta_y_debajo_cada_fuente():
    motor = MotorDePrueba(resultado(fuentes=["a.pdf", "b.txt"]))

    salida = responder("pregunta", motor)

    assert salida == "Hola\n\n**Fuentes:**\n- `a.pdf`\n- `b.txt`"
    assert motor.preguntas == ["pregunta"]


def test_recorta_la_pregunta_antes_de_enviarla():
    motor = MotorDePrueba()

    responder("  \n pregunta \t ", motor)

    assert motor.preguntas == ["pregunta"]


def test_no_repite_fuentes_y_respeta_el_orden_de_llegada():
    motor = MotorDePrueba(resultado(fuentes=["b.txt", "a.pdf", "b.txt", "a.pdf"]))

    assert responder("p", motor).endswith("**Fuentes:**\n- `b.txt`\n- `a.pdf`")


def lo_que_se_ve_como_codigo(markdown):
    return [
        hijo.content
        for bloque in MarkdownIt().parse(markdown)
        for hijo in bloque.children or []
        if hijo.type == "code_inline"
    ]


@pytest.mark.parametrize(
    "nombre",
    [
        "mi_archivo_v2.pdf",
        "*nota*.txt",
        "[borrador](x).md",
        "<b>&amp;.txt",
        "1. introduccion.pdf",
        "- guion.txt",
        "+ mas.txt",
        "costo $$x^2$$.txt",
        "www.ejemplo.com.pdf",
        "a@b.com.txt",
        "con `comillas` dentro.txt",
        "`empieza y termina`",
    ],
)
def test_los_nombres_de_archivo_se_muestran_literalmente(nombre):
    motor = MotorDePrueba(resultado(fuentes=[nombre]))

    assert lo_que_se_ve_como_codigo(responder("p", motor)) == [nombre]


def test_los_saltos_de_linea_y_espacios_sobrantes_de_un_nombre_no_rompen_la_lista():
    motor = MotorDePrueba(resultado(fuentes=["    uno\ndos.txt "]))

    assert lo_que_se_ve_como_codigo(responder("p", motor)) == ["uno dos.txt"]


@pytest.mark.parametrize(
    "respuesta",
    [
        "Mira:\n```python\nx = 1",
        "~~~\ntexto",
        "````\n```\nsigue dentro",
        "```\ncerrado\n```\ny otro\n```",
    ],
)
def test_un_bloque_de_codigo_sin_cerrar_no_se_traga_las_fuentes(respuesta):
    motor = MotorDePrueba(resultado(respuesta=respuesta))

    html = MarkdownIt().render(responder("p", motor))

    assert "<strong>Fuentes:</strong>" in html
    assert "<li><code>a.pdf</code></li>" in html


def test_un_bloque_de_codigo_cerrado_no_se_modifica():
    motor = MotorDePrueba(resultado(respuesta="```\nx\n```"))

    assert responder("p", motor).startswith("```\nx\n```\n\n**Fuentes:**")


def test_una_pregunta_nula_se_trata_como_vacia():
    assert responder(None, MotorDePrueba()) == MENSAJE_PREGUNTA_VACIA


@pytest.mark.parametrize("fuentes", [[], ["", "  "]])
def test_sin_fuentes_utiles_lo_avisa(fuentes):
    motor = MotorDePrueba(resultado(fuentes=fuentes, extra="se ignora"))

    assert responder("p", motor) == "Hola\n\nSin fuentes"


@pytest.mark.parametrize(
    "invalido",
    [
        None,
        "texto",
        ["lista"],
        {},
        {"respuesta": "Hola"},
        {"fuentes": []},
        {"respuesta": None, "fuentes": []},
        {"respuesta": 123, "fuentes": []},
        {"respuesta": "", "fuentes": []},
        {"respuesta": "   ", "fuentes": []},
        {"respuesta": "Hola", "fuentes": None},
        {"respuesta": "Hola", "fuentes": "a.pdf"},
        {"respuesta": "Hola", "fuentes": ("a.pdf",)},
        {"respuesta": "Hola", "fuentes": ["a.pdf", 1]},
        {"respuesta": "Hola", "fuentes": [None]},
    ],
)
def test_un_resultado_fuera_de_contrato_muestra_el_mensaje_amigable(invalido, caplog):
    assert responder("p", lambda _: invalido) == MENSAJE_ERROR
    assert caplog.records


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError(r"fallo en C:\secreto\x.py sk-fake"),
        TimeoutError("tiempo"),
        ConnectionError("conexión"),
        KeyError("clave"),
    ],
)
def test_un_error_del_motor_se_oculta_al_usuario_y_se_registra(error, caplog):
    assert responder("p", MotorDePrueba(error)) == MENSAJE_ERROR
    assert caplog.records[0].exc_info[1] is error


def test_despues_de_un_error_la_siguiente_pregunta_se_responde():
    motor = MotorDePrueba(RuntimeError("uno"), resultado())

    responder("primera", motor)

    assert responder("segunda", motor).startswith("Hola")


@pytest.mark.parametrize("pregunta", ["", "   ", "\n\n", "\t \n"])
def test_una_pregunta_vacia_no_llega_al_motor(pregunta):
    motor = MotorDePrueba()

    assert responder(pregunta, motor) == MENSAJE_PREGUNTA_VACIA
    assert motor.preguntas == []


@pytest.mark.parametrize("relleno", ["", "   "])
def test_el_limite_de_caracteres_se_admite(relleno):
    motor = MotorDePrueba()
    pregunta = "a" * LIMITE_CARACTERES

    responder(f"{relleno}{pregunta}{relleno}", motor)

    assert motor.preguntas == [pregunta]


def test_una_pregunta_que_supera_el_limite_no_llega_al_motor():
    motor = MotorDePrueba()

    assert responder("a" * (LIMITE_CARACTERES + 1), motor) == MENSAJE_PREGUNTA_LARGA
    assert motor.preguntas == []
    assert "2000" in MENSAJE_PREGUNTA_LARGA
