"""La corrida del golden set: índice temporal, respuestas, costo e informe."""

import json
import shutil
from dataclasses import asdict, dataclass
from importlib.util import find_spec
from pathlib import Path

from llama_index.core import VectorStoreIndex
from llama_index.core.schema import MetadataMode
from llama_index.core.utils import get_tokenizer

from src.webagent.documents import DEFAULT_DATA_DIR
from src.webagent.engine import Conversation, in_reading_order
from src.webagent.index import sync_index
from tests.eval.costs import MeteredLLM, Usage, average_cost
from tests.eval.golden import Question

BOOK_PATH = DEFAULT_DATA_DIR / "computer-history.pdf"
REPORT_PATH = Path(__file__).resolve().parents[2] / "eval_report.json"
METRIC_NAMES = ("faithfulness", "answer_relevancy", "contextual_recall")
E2E_IDS = ("q02", "q08", "q10")
_DEPENDENCIES = ("deepeval", "playwright", "pytest_playwright")


class PrerequisiteError(Exception):
    pass


@dataclass(frozen=True)
class Chunk:
    file: str
    page: str | None
    text: str


@dataclass(frozen=True)
class Answer:
    question: Question
    respuesta: str
    fuentes: list[str]
    chunks: list[Chunk]
    usage: Usage


def check_prerequisites(api_key: str, book_path: Path = BOOK_PATH, find=find_spec) -> None:
    missing = [name for name in _DEPENDENCIES if find(name) is None]
    problems = []
    if not api_key.strip():
        problems.append("falta OPENAI_API_KEY (ver .env.example)")
    if not Path(book_path).is_file():
        problems.append(f"falta {Path(book_path).name} en data/")
    if missing:
        problems.append(f"faltan {', '.join(missing)}: pip install -r requirements-eval.txt")
    if problems:
        raise PrerequisiteError(f"No se puede evaluar: {'; '.join(problems)}.")


def build_book_index(workdir: Path, book_path: Path = BOOK_PATH, embed_model=None):
    """Un índice con solo el libro; devuelve (índice, carpeta de documentos)."""
    data_dir = workdir / "data"
    data_dir.mkdir(parents=True)
    shutil.copy(book_path, data_dir)
    result = sync_index(data_dir, workdir / "index", embed_model=embed_model)
    return result.index, data_dir


class Report:
    """El informe de una corrida; se reescribe entero, así nunca mezcla dos."""

    def __init__(self, path: Path = REPORT_PATH):
        self._path = path
        self._data = {
            "complete": False,
            "error": None,
            "average_cost_usd": 0.0,
            "judge_cost_usd": 0.0,
            "questions": {},
            "e2e": {},
        }
        self.write()

    def add_answer(self, answer: Answer, section: str = "questions") -> None:
        self._data[section][answer.question.id] = {
            "input": answer.question.input,
            "answer": answer.respuesta,
            "sources": answer.fuentes,
            **asdict(answer.usage),
            "cost_usd": answer.usage.cost_usd,
            "metrics": {},
            "reasons": {},
        }
        # El promedio es solo del golden set; las e2e repiten preguntas.
        costs = [entry["cost_usd"] for entry in self._data["questions"].values()]
        self._data["average_cost_usd"] = average_cost(costs)
        self.write()

    def add_metric(
        self,
        question_id: str,
        metric: str,
        score: float | None,
        section: str = "questions",
        reason: str | None = None,
    ) -> None:
        entry = self._data[section][question_id]
        entry["metrics"][metric] = score
        entry["reasons"][metric] = reason
        self.write()

    def add_judge_cost(self, cost_usd: float) -> None:
        self._data["judge_cost_usd"] += cost_usd
        self.write()

    def finish(self, questions: list[Question]) -> None:
        """Completo solo con todas las preguntas, e2e y métricas, y sin errores."""
        sourced = {question.id for question in questions if question.source}
        expected = {"questions": [question.id for question in questions], "e2e": E2E_IDS}
        self._data["complete"] = not self._data["error"] and all(
            self._is_measured(section, name, name in sourced)
            for section, names in expected.items()
            for name in names
        )
        self.write()

    def _is_measured(self, section: str, question_id: str, has_metrics: bool) -> bool:
        entry = self._data[section].get(question_id)
        if entry is None:
            return False
        return not has_metrics or all(
            entry["metrics"].get(metric) is not None for metric in METRIC_NAMES
        )

    def summary(self) -> list[str]:
        """Una línea por pregunta y los totales, para la consola."""
        lines = []
        for section in ("questions", "e2e"):
            for name, entry in self._data[section].items():
                scores = " ".join(
                    f"{metric}={'-' if score is None else format(score, '.2f')}"
                    for metric, score in entry["metrics"].items()
                )
                lines.append(
                    f"{'e2e ' if section == 'e2e' else ''}{name}: "
                    f"{entry['input_tokens']} entrada, {entry['output_tokens']} salida, "
                    f"{entry['embedding_tokens']} embedding, US$ {entry['cost_usd']:.6f} {scores}"
                )
        lines.append(f"Costo promedio por pregunta: US$ {self._data['average_cost_usd']:.6f}")
        lines.append(f"Costo del juez: US$ {self._data['judge_cost_usd']:.6f}")
        return lines

    def fail(self, error: BaseException) -> None:
        # Solo el tipo: el mensaje puede traer la API key o rutas locales.
        self._data["error"] = type(error).__name__
        self.write()

    def write(self) -> None:
        text = json.dumps(self._data, ensure_ascii=False, indent=2)
        self._path.write_text(text, encoding="utf-8")


def answer_question(
    question: Question, index: VectorStoreIndex, llm: MeteredLLM, data_dir: Path, top_k: int
) -> Answer:
    result = Conversation(index, llm=llm, top_k=top_k, data_dir=data_dir).ask(question.input)
    usage = llm.take(embedding_tokens=len(get_tokenizer()(question.input)))
    # Sin historial, el motor busca con la pregunta tal cual: son los mismos chunks.
    nodes = index.as_retriever(similarity_top_k=top_k).retrieve(question.input)
    chunks = [
        Chunk(
            node.node.metadata.get("file_name", ""),
            node.node.metadata.get("page_label"),
            node.node.get_content(MetadataMode.NONE),
        )
        for node in in_reading_order(nodes)
    ]
    return Answer(question, result["respuesta"], result["fuentes"], chunks, usage)


def run_golden_set(
    questions: list[Question],
    index: VectorStoreIndex,
    llm,
    report: Report,
    data_dir: Path,
    top_k: int,
) -> dict[str, Answer]:
    meter = MeteredLLM(llm)
    answers = {}
    try:
        for question in questions:
            answers[question.id] = answer_question(question, index, meter, data_dir, top_k)
            report.add_answer(answers[question.id])
    except BaseException as error:
        report.fail(error)
        raise
    return answers
