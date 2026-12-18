"""Confere a cadeia de suprimentos do repositório, fora do contêiner (o Dockerfile e o .github não entram na imagem).

Reprova: imagem de base sem tag de patch e digest, Python 3.13 abaixo de 3.13.18, imagem sem HEALTHCHECK em /healthz,
uvicorn sem `--no-server-header`, segredo gravado na imagem, Dependabot sem uv, GitHub Actions ou Docker semanal,
CODEOWNERS sem o dono nos caminhos de CI e de agentes, e CI ou scripts/verificar sem auditoria de dependências.
Uso: python3 scripts/check_supply_chain.py [raiz do repositório]. Código 0: limpo. 1: problema.
"""
import re
import sys
from pathlib import Path

OWNER = "@rodrigodias-evofit"
OWNED = ["*", "/.github/", "/AGENTS.md", "/CLAUDE.md", "/.claude/", "/.vscode/", "/.cursor/", "/.mcp.json", "/.devcontainer/"]
DIGEST = r"@sha256:[0-9a-f]{64}"
AUDIT = "pip-audit==2.10.1 pip-audit --requirement"


def check_dockerfile(text):
    problems = []
    lines = text.splitlines()
    images = [line.split()[1] for line in lines if line.startswith("FROM ") and not line.startswith("FROM base")]
    images += re.findall(r"COPY --from=(\S+)", text)
    for image in images:
        if not re.fullmatch(r"[\w./-]+:\d+\.\d+\.\d+[\w.-]*" + DIGEST, image):
            problems.append(f"Dockerfile: imagem sem tag de patch e digest: {image}")
    python = re.search(r"FROM python:3\.13\.(\d+)-slim-trixie@", text)
    if not python or int(python.group(1)) < 18:
        problems.append("Dockerfile: a base precisa ser python:3.13.N-slim-trixie com N >= 18")
    if re.search(r"^\s*(ENV|ARG)\b.*PDF_SHARED_SECRET", text, re.M):
        problems.append("Dockerfile: PDF_SHARED_SECRET gravado na imagem; passe com `docker run -e`")
    if not re.search(r"^HEALTHCHECK .*\\\n\s*CMD \[\"python\", \"-c\", \".*urllib\.request\.urlopen\('http://127\.0\.0\.1:4312/healthz'", text, re.M):
        problems.append("Dockerfile: falta HEALTHCHECK em http://127.0.0.1:4312/healthz com urllib")
    cmd = [line for line in lines if line.startswith("CMD [\"uvicorn\"")]
    if len(cmd) != 1 or '"--no-server-header"' not in cmd[0]:
        problems.append("Dockerfile: o uvicorn precisa de --no-server-header")
    return problems


def check_dependabot(text):
    problems = []
    for ecosystem in ("uv", "github-actions", "docker"):
        if f"package-ecosystem: {ecosystem}\n" not in text:
            problems.append(f"dependabot.yml: falta package-ecosystem {ecosystem}")
    if text.count("interval: weekly") != 3:
        problems.append("dependabot.yml: cada entrada precisa de interval: weekly")
    limits = [int(n) for n in re.findall(r"open-pull-requests-limit: (\d+)", text)]
    if len(limits) != 3 or max(limits) > 3:
        problems.append("dependabot.yml: cada entrada precisa de open-pull-requests-limit de no máximo 3")
    return problems


def check_codeowners(text):
    lines = {line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")}
    return [f"CODEOWNERS: falta `{path} {OWNER}`" for path in OWNED if f"{path} {OWNER}" not in lines]


def check_audit(ci, verificar):
    problems = []
    for name, text in (("pdf.yml", ci), ("scripts/verificar", verificar)):
        if AUDIT not in text:
            problems.append(f"{name}: falta a auditoria de dependências ({AUDIT})")
        if "-e PDF_SHARED_SECRET" not in text:
            problems.append(f"{name}: o teste precisa receber PDF_SHARED_SECRET por `docker run -e`")
        if "--network none" not in text:
            problems.append(f"{name}: o contêiner de teste roda sem rede")
    if "check_supply_chain.py" not in ci or "check_supply_chain.py" not in verificar:
        problems.append("este verificador precisa rodar no CI e no scripts/verificar")
    return problems


def check(root):
    def read(path):
        file = root / path
        return file.read_text(encoding="utf-8") if file.is_file() else ""

    return (check_dockerfile(read("Dockerfile")) + check_dependabot(read(".github/dependabot.yml"))
            + check_codeowners(read(".github/CODEOWNERS"))
            + check_audit(read(".github/workflows/pdf.yml"), read("scripts/verificar")))


def main(argv):
    root = Path(argv[1] if len(argv) > 1 else Path(__file__).resolve().parents[1])
    problems = check(root)
    for problem in problems:
        print(problem)
    print("cadeia de suprimentos: " + ("REPROVADO" if problems else "ok"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
