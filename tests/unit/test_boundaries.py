import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_boundaries.py"


def run(*args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


def package(tmp_path, name: str, code: str):
    root = tmp_path / "evo_pdf"
    for folder in ("qa", "layout"):
        (root / folder).mkdir(parents=True)
        (root / folder / "__init__.py").write_text("")
    (root / name).write_text(code)
    return root


@pytest.mark.parametrize("name, code", [
    ("qa/a.py", "from evo_pdf.layout import day"),
    ("qa/a.py", "from evo_pdf.layout.day import x"),
    ("qa/a.py", "import evo_pdf.layout.day"),
    ("qa/a.py", "from ..layout import day"),
    ("qa/a.py", "from .. import layout"),
    ("qa/a.py", "def f():\n    from evo_pdf import layout"),
    ("layout/a.py", "from evo_pdf.qa.slack import page_slack_mm"),
    ("layout/a.py", "from ..qa import slack"),
    ("schemas.py", "from .qa import slack"),
    ("schemas.py", "from . import layout"),
    ("schemas.py", "import evo_pdf.qa"),
])
def test_reprova_violacao(tmp_path, name, code):
    result = run(package(tmp_path, name, code))
    assert result.returncode == 1, result.stdout + result.stderr
    assert name in result.stdout


@pytest.mark.parametrize("name, code", [
    ("qa/a.py", "from .slack import x\nfrom ..escape import esc\nimport json"),
    ("layout/a.py", "from evo_pdf.css import font_face_css\nfrom . import day"),
    ("schemas.py", "from typing import Literal"),
    ("render.py", "from .qa import slack\nfrom .layout import day"),
])
def test_aprova_importacao_permitida(tmp_path, name, code):
    result = run(package(tmp_path, name, code))
    assert result.returncode == 0, result.stdout + result.stderr


def test_aprova_o_codigo_atual():
    assert run().returncode == 0


def test_pasta_sem_codigo_nao_passa(tmp_path):
    assert run(tmp_path / "nada").returncode == 2
