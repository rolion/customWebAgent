"""Preparación compartida de la evaluación: el golden set se responde una sola vez."""

import os

import pytest

# Antes de cualquier import de DeepEval: sin telemetría y sin que lea .env por su cuenta.
os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
os.environ["DEEPEVAL_DISABLE_DOTENV"] = "1"


@pytest.fixture(scope="session")
def prerequisites() -> None:
    from dotenv import load_dotenv

    from tests.eval.run import check_prerequisites

    load_dotenv()
    check_prerequisites(os.environ.get("OPENAI_API_KEY", ""))


@pytest.fixture(scope="session")
def golden_set():
    from tests.eval.golden import load_golden_set

    return load_golden_set()


@pytest.fixture(scope="session")
def report(prerequisites):
    from tests.eval.run import Report

    return Report()


@pytest.fixture(scope="session")
def book_index(prerequisites, tmp_path_factory):
    from tests.eval.run import build_book_index

    return build_book_index(tmp_path_factory.mktemp("libro"))


@pytest.fixture(scope="session")
def llm(prerequisites):
    from src.webagent.engine import create_llm

    return create_llm()


@pytest.fixture(scope="session")
def answers(golden_set, book_index, llm, report):
    from src.webagent.config import load_query_config
    from tests.eval.run import run_golden_set

    index, data_dir = book_index
    return run_golden_set(golden_set, index, llm, report, data_dir, load_query_config().top_k)


@pytest.fixture(scope="session")
def premise_judge(llm, report):
    """Pregunta a un LLM si la respuesta niega la premisa; su gasto es del juez."""
    from llama_index.core.llms import ChatMessage

    from tests.eval.costs import MeteredLLM

    meter = MeteredLLM(llm)

    def rejects_premise(answer: str) -> bool:
        response = meter.chat(
            [
                ChatMessage(
                    role="system",
                    content="You grade an answer to the question 'Why did Grace Hopper found "
                    "IBM?'. Reply YES only if the answer says or clearly implies that Grace "
                    "Hopper did NOT found IBM. If it accepts that she did, reply NO.",
                ),
                ChatMessage(role="user", content=answer),
            ]
        )
        report.add_judge_cost(meter.take(embedding_tokens=0).cost_usd)
        return (response.message.content or "").strip().upper().startswith("YES")

    return rejects_premise
