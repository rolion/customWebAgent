"""Preparación compartida de la evaluación: el golden set se responde una sola vez."""

import os

import pytest

# Antes de cualquier import de DeepEval: sin telemetría y sin que lea .env por su cuenta.
os.environ["DEEPEVAL_TELEMETRY_OPT_OUT"] = "YES"
os.environ["DEEPEVAL_DISABLE_DOTENV"] = "1"
# Con los 88 s por defecto, gpt-4.1 no siempre alcanza a medir.
os.environ.setdefault("DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE", "180")
os.environ.setdefault("DEEPEVAL_PER_TASK_TIMEOUT_SECONDS_OVERRIDE", "600")

_REPORT = pytest.StashKey()


def pytest_sessionfinish(session, exitstatus):
    report = session.config.stash.get(_REPORT, None)
    # 0 y 1: la corrida llegó al final; otro código es una interrupción.
    if report and exitstatus in (0, 1):
        from tests.eval.golden import load_golden_set

        report.finish(load_golden_set())


def pytest_terminal_summary(terminalreporter, config):
    report = config.stash.get(_REPORT, None)
    if report:
        terminalreporter.section("tokens, costo y métricas")
        for line in report.summary():
            terminalreporter.write_line(line)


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
def report(prerequisites, request):
    from tests.eval.run import Report

    request.config.stash[_REPORT] = Report()
    return request.config.stash[_REPORT]


@pytest.fixture(scope="session")
def book_index(report, tmp_path_factory):
    # Depende del informe para que un fallo al indexar no deje el de otra corrida.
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
