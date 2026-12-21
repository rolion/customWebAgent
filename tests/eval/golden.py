"""Carga y validación del golden set de la evaluación."""

import json
from dataclasses import dataclass
from pathlib import Path

GOLDEN_SET_PATH = Path(__file__).resolve().parents[1] / "golden_set.json"
MIN_QUESTIONS = 10
OUT_OF_SCOPE = "out_of_scope"
# El libro tiene 56 páginas en el PDF y la primera no lleva número impreso.
PDF_PAGE_COUNT = 56
# El JSON usa el número impreso; la app cita el índice del PDF.
PRINTED_TO_PDF_OFFSET = 1


class GoldenSetError(Exception):
    pass


@dataclass(frozen=True)
class Source:
    file: str
    section: str
    pages: tuple[int, ...]

    @property
    def pdf_pages(self) -> tuple[int, ...]:
        return tuple(page + PRINTED_TO_PDF_OFFSET for page in self.pages)


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    input: str
    expected_output: str
    source: Source | None


def load_golden_set(path: Path = GOLDEN_SET_PATH) -> list[Question]:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise GoldenSetError(f"No se pudo leer el golden set: {error}") from error
    return parse_golden_set(raw)


def parse_golden_set(raw: object) -> list[Question]:
    if not isinstance(raw, list) or len(raw) < MIN_QUESTIONS:
        raise GoldenSetError(f"El golden set debe ser una lista de {MIN_QUESTIONS} o más.")

    questions = [_parse_question(item) for item in raw]
    ids = [question.id for question in questions]
    repeated = sorted({item for item in ids if ids.count(item) > 1})
    if repeated:
        raise GoldenSetError(f"Id repetido: {', '.join(repeated)}")
    return questions


def _parse_question(item: dict) -> Question:
    name = item.get("id", "?")
    values = {
        field: _text(item, field, name)
        for field in ("id", "type", "input", "expected_output")
    }
    source = item.get("source")
    if source is None:
        if values["type"] != OUT_OF_SCOPE:
            raise GoldenSetError(f"{name}: falta source.")
        return Question(**values, source=None)
    return Question(**values, source=_parse_source(source, name))


def _parse_source(source: dict, name: str) -> Source:
    pages = source.get("pages")
    last_printed = PDF_PAGE_COUNT - PRINTED_TO_PDF_OFFSET
    valid = isinstance(pages, list) and pages and all(
        type(page) is int and 1 <= page <= last_printed for page in pages
    )
    if not valid:
        raise GoldenSetError(f"{name}: pages debe listar páginas entre 1 y {last_printed}.")
    return Source(_text(source, "file", name), _text(source, "section", name), tuple(pages))


def _text(item: dict, field: str, name: str) -> str:
    value = item.get(field)
    if not isinstance(value, str) or not value.strip():
        raise GoldenSetError(f"{name}: falta {field}.")
    return value
