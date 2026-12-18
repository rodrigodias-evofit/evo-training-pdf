"""O verificador da cadeia de suprimentos (`scripts/check_supply_chain.py`) reprova cada desvio.

O Dockerfile e o .github não entram na imagem de teste: o arquivo real é conferido fora do contêiner, pelo
scripts/verificar e pelo CI. Aqui o verificador roda sobre um repositório mínimo em pasta temporária.
"""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_supply_chain.py"
D = "@sha256:" + "a" * 64

DOCKERFILE = f"""FROM python:3.13.18-slim-trixie{D} AS base
COPY --from=ghcr.io/astral-sh/uv:0.13.15{D} /uv /usr/local/bin/uv
FROM base AS test
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src
FROM base AS runtime
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \\
  CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:4312/healthz', timeout=4).status == 200 else 1)"]
CMD ["uvicorn", "evo_pdf.main:app", "--host", "0.0.0.0", "--port", "4312", "--no-server-header"]
"""
ENTRY = "  - package-ecosystem: {}\n    schedule:\n      interval: weekly\n    open-pull-requests-limit: 2\n"
DEPENDABOT = "version: 2\nupdates:\n" + "".join(ENTRY.format(e) for e in ("uv", "github-actions", "docker"))
CODEOWNERS = "".join(f"{p} @rodrigodias-evofit\n" for p in
                     ("*", "/.github/", "/AGENTS.md", "/CLAUDE.md", "/.claude/", "/.vscode/", "/.cursor/", "/.mcp.json",
                      "/.devcontainer/"))
RUNNER = """python3 scripts/check_supply_chain.py
docker run --rm --network none -m 768m -e PDF_SHARED_SECRET evo-training-pdf:test
pipx run --spec pip-audit==2.10.1 pip-audit --requirement r.txt --require-hashes --disable-pip
"""
FILES = {"Dockerfile": DOCKERFILE, ".github/dependabot.yml": DEPENDABOT, ".github/CODEOWNERS": CODEOWNERS,
         ".github/workflows/pdf.yml": RUNNER, "scripts/verificar": RUNNER}


def repo(tmp_path: Path, path: str | None = None, old: str = "", new: str = "") -> Path:
    for name, text in FILES.items():
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text.replace(old, new) if name == path else text)
    return tmp_path


def run(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, text=True)


def test_repositorio_certo_passa(tmp_path):
    result = run(repo(tmp_path))
    assert (result.returncode, result.stdout) == (0, "cadeia de suprimentos: ok\n")


@pytest.mark.parametrize("path, old, new, message", [
    ("Dockerfile", f"slim-trixie{D}", "slim-trixie", "imagem sem tag de patch e digest"),
    ("Dockerfile", f"uv:0.13.15{D}", "uv:0.13.15", "imagem sem tag de patch e digest"),
    ("Dockerfile", "python:3.13.18-", "python:3.13.17-", "N >= 18"),
    ("Dockerfile", "PYTHONPATH=/app/src\n", "PYTHONPATH=/app/src PDF_SHARED_SECRET=valor-ficticio\n", "gravado na imagem"),
    ("Dockerfile", "4312/healthz", "4312/", "falta HEALTHCHECK"),
    ("Dockerfile", ', "--no-server-header"', "", "--no-server-header"),
    (".github/dependabot.yml", "package-ecosystem: uv", "package-ecosystem: pip", "falta package-ecosystem uv"),
    (".github/dependabot.yml", "interval: weekly", "interval: daily", "interval: weekly"),
    (".github/dependabot.yml", "open-pull-requests-limit: 2", "open-pull-requests-limit: 10", "no máximo 3"),
    (".github/CODEOWNERS", "/.mcp.json @rodrigodias-evofit\n", "", "/.mcp.json"),
    (".github/workflows/pdf.yml", "pip-audit==2.10.1 pip-audit", "pip-audit", "auditoria de dependências"),
    ("scripts/verificar", "-e PDF_SHARED_SECRET ", "", "docker run -e"),
    ("scripts/verificar", "--network none ", "", "sem rede"),
])
def test_cada_desvio_reprova(tmp_path, path, old, new, message):
    result = run(repo(tmp_path, path, old, new))
    assert result.returncode == 1
    assert message in result.stdout
    assert result.stdout.endswith("cadeia de suprimentos: REPROVADO\n")
