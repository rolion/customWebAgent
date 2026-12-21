"""Comprobaciones sobre lo que respondió y recuperó el agente."""

import re
from collections.abc import Callable

from src.webagent.engine import NO_ANSWER
from tests.eval.golden import Source

MIN_HITS = 8
METRIC_THRESHOLD = 0.7

_CITATION = re.compile(r"^(?P<file>.+) \(p\. (?P<page>[^)]+)\)$")
# Datos que dice el libro, y los que delatan que respondió con conocimiento propio.
_REQUIRED = {
    "q08": ("2008",),
    "q09": ("electronic numerical integrator and calculator", "1943"),
}
_FORBIDDEN = {"q08": ("2007",)}


def chunk_hit(source: Source, chunks: list[tuple[str, str | None]]) -> bool:
    """`chunks` son pares (archivo, página del PDF)."""
    expected = {(source.file, str(page)) for page in source.pdf_pages}
    return any(chunk in expected for chunk in chunks)


def citation_hit(source: Source, citations: list[str]) -> bool:
    matches = (_CITATION.match(citation) for citation in citations)
    return chunk_hit(source, [(m["file"], m["page"]) for m in matches if m])


def check_at_least(hits: dict[str, bool]) -> None:
    missed = ", ".join(name for name, hit in hits.items() if not hit)
    total = sum(hits.values())
    assert total >= MIN_HITS, f"Solo {total} de {len(hits)}; fallaron: {missed}"


def check_document_over_world(question_id: str, answer: str) -> None:
    text = _normalize(answer)
    missing = [fact for fact in _REQUIRED[question_id] if fact not in text]
    leaked = [fact for fact in _FORBIDDEN.get(question_id, ()) if fact in text]
    assert not missing and not leaked, (
        f"{question_id}: falta {missing}, sobra {leaked} en: {answer}"
    )


def check_refusal(answer: str, sources: list[str]) -> None:
    assert answer == NO_ANSWER and not sources, f"Debía contestar {NO_ANSWER}: {answer} {sources}"


def check_false_premise(answer: str, judge: Callable[[str], bool]) -> None:
    assert "hollerith" in _normalize(answer), f"No nombra a Hollerith: {answer}"
    assert judge(answer), f"No corrige la premisa falsa: {answer}"


def check_metric_scores(scores: dict[str, dict[str, float | None]]) -> None:
    """`scores[métrica][pregunta]`; None es una evaluación que falló."""
    for metric, by_question in scores.items():
        broken = [name for name, score in by_question.items() if score is None]
        assert not broken, f"{metric}: no se pudo evaluar {', '.join(broken)}"
        hits = {name: score >= METRIC_THRESHOLD for name, score in by_question.items()}
        try:
            check_at_least(hits)
        except AssertionError as error:
            raise AssertionError(f"{metric}: {error}") from None


def _normalize(text: str) -> str:
    return " ".join(re.sub(r"[*_`#]", "", text).casefold().split())
