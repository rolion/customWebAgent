import pytest
from markdown_it import MarkdownIt

from src.webagent.ui import (
    LIMITE_CARACTERES,
    MENSAJE_ERROR,
    MENSAJE_PREGUNTA_LARGA,
    MENSAJE_PREGUNTA_VACIA,
    responder,
    turnos_visibles,
)


class MotorDePrueba:
    """Registra las preguntas y devuelve (o lanza) los resultados en orden."""

    def __init__(self, *resultados):
        self.preguntas = []
        self.turnos = []
        self._resultados = list(resultados) or [{"respuesta": "Hola", "fuentes": ["a.pdf"]}]

    def __call__(self, pregunta, turnos):
        self.preguntas.append(pregunta)
        self.turnos.append(turnos)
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

    assert salida == ["Hola", "**Fuentes:**\n- `a.pdf`\n- `b.txt`"]
    assert motor.preguntas == ["pregunta"]


def test_recorta_la_pregunta_antes_de_enviarla():
    motor = MotorDePrueba()

    responder("  \n pregunta \t ", motor)

    assert motor.preguntas == ["pregunta"]


def test_no_repite_fuentes_y_respeta_el_orden_de_llegada():
    motor = MotorDePrueba(resultado(fuentes=["b.txt", "a.pdf", "b.txt", "a.pdf"]))

    assert responder("p", motor)[1].endswith("**Fuentes:**\n- `b.txt`\n- `a.pdf`")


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

    assert lo_que_se_ve_como_codigo(responder("p", motor)[1]) == [nombre]


def test_los_saltos_de_linea_y_espacios_sobrantes_de_un_nombre_no_rompen_la_lista():
    motor = MotorDePrueba(resultado(fuentes=["    uno\ndos.txt "]))

    assert lo_que_se_ve_como_codigo(responder("p", motor)[1]) == ["uno dos.txt"]


@pytest.mark.parametrize(
    "respuesta",
    [
        "Mira:\n```python\nx = 1",
        "```npm install``` instala las dependencias.",
        "1. Paso:\n   ```bash\n   npm i",
        "- ```\n  x\n  ```",
        "<pre>\nabc",
        "Cuesta $$5",
    ],
)
def test_nada_de_la_respuesta_puede_afectar_a_las_fuentes(respuesta):
    motor = MotorDePrueba(resultado(respuesta=respuesta))

    assert responder("p", motor) == [respuesta, "**Fuentes:**\n- `a.pdf`"]


def test_una_pregunta_nula_se_trata_como_vacia():
    assert responder(None, MotorDePrueba()) == MENSAJE_PREGUNTA_VACIA


@pytest.mark.parametrize("fuentes", [[], ["", "  "]])
def test_sin_fuentes_utiles_lo_avisa(fuentes):
    motor = MotorDePrueba(resultado(fuentes=fuentes, extra="se ignora"))

    assert responder("p", motor) == ["Hola", "Sin fuentes"]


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
    assert responder("p", lambda *_: invalido) == MENSAJE_ERROR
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
def test_un_error_del_motor_se_oculta_al_usuario_y_solo_registra_su_tipo(error, caplog):
    assert responder("la pregunta", MotorDePrueba(error)) == MENSAJE_ERROR

    [registro] = caplog.records
    assert type(error).__name__ in registro.getMessage()
    assert registro.exc_info is None
    assert str(error) not in caplog.text and "la pregunta" not in caplog.text


def test_despues_de_un_error_la_siguiente_pregunta_se_responde():
    motor = MotorDePrueba(RuntimeError("uno"), resultado())

    responder("primera", motor)

    assert responder("segunda", motor)[0] == "Hola"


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


def mensaje(rol, texto):
    return {"role": rol, "content": texto}


def turno(pregunta, respuesta):
    return [
        mensaje("user", pregunta),
        mensaje("assistant", respuesta),
        mensaje("assistant", "Sin fuentes"),
    ]


def test_los_turnos_visibles_son_las_preguntas_respondidas():
    historial = [
        *turno(" uno ", "Uno."),
        mensaje("user", "falla"),
        mensaje("assistant", MENSAJE_ERROR),
        *turno("dos", "Dos."),
    ]

    assert turnos_visibles(historial) == [("uno", "Uno."), ("dos", "Dos.")]


def test_lee_el_contenido_en_bloques_de_gradio():
    historial = turno([{"type": "text", "text": "uno"}], [{"type": "text", "text": "Uno."}])

    assert turnos_visibles(historial) == [("uno", "Uno.")]


def test_entrega_los_turnos_al_motor():
    motor = MotorDePrueba()

    responder("¿y eso?", motor, [("uno", "Uno.")])

    assert motor.turnos == [[("uno", "Uno.")]]


class PanicoDeChroma(BaseException):
    """Como la PanicException de Chroma, que no hereda de Exception."""


def test_un_fallo_que_no_es_exception_tampoco_deja_colgado_el_chat(caplog):
    def motor(*_):
        raise PanicoDeChroma("sk-fake")

    assert responder("p", motor) == MENSAJE_ERROR
    assert "PanicoDeChroma" in caplog.text and "sk-fake" not in caplog.text


def test_no_oculta_una_interrupcion_del_usuario():
    def motor(*_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        responder("p", motor)
