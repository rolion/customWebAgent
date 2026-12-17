"""La evaluación no se cuela en las otras suites ni en el repositorio."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]


def _run(*command: str) -> subprocess.CompletedProcess:
    environment = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    return subprocess.run(
        command, cwd=_ROOT, env=environment, capture_output=True, text=True, errors="replace"
    )


def _collected(marker: str) -> list[str]:
    result = _run(sys.executable, "-m", "pytest", "--collect-only", "-q", "-m", marker)
    return [line for line in result.stdout.splitlines() if "::" in line]


def test_el_marker_eval_selecciona_solo_la_evaluacion_y_completa():
    selected = _collected("eval")

    assert selected and all(line.startswith("tests/eval/") for line in selected)
    in_folder = _run(
        sys.executable, "-m", "pytest", "--collect-only", "-q", "-m", "", "tests/eval"
    ).stdout.splitlines()
    assert len(selected) == len([line for line in in_folder if "::" in line])


def test_la_integracion_no_incluye_la_evaluacion():
    assert not [line for line in _collected("integration") if line.startswith("tests/eval/")]


def test_los_modulos_de_evaluacion_no_importan_deepeval_al_recogerse():
    script = (
        "import importlib, pathlib, sys\n"
        "for path in pathlib.Path('tests/eval').glob('*.py'):\n"
        "    importlib.import_module(f'tests.eval.{path.stem}')\n"
        "sys.exit('deepeval' in sys.modules)\n"
    )

    result = _run(sys.executable, "-c", script)

    assert result.returncode == 0, result.stderr


def test_el_plugin_de_deepeval_esta_desactivado():
    assert "-p no:deepeval" in (_ROOT / "pytest.ini").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "path, ignored",
    [
        ("data/computer-history.pdf", False),
        ("data/propio.pdf", True),
        ("data/sub/computer-history.pdf", True),
        ("data/otro.txt", True),
        ("eval_report.json", True),
    ],
)
def test_solo_se_versiona_el_libro(path, ignored):
    result = _run("git", "check-ignore", "-q", "--no-index", path)

    assert (result.returncode == 0) is ignored
