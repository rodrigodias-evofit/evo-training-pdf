"""Reprova importação proibida entre as partes do serviço.

Regras: `qa/` não importa `layout/`; `layout/` não importa `qa/`; `schemas.py` não importa nenhum dos dois.
Uso: python3 scripts/check_boundaries.py [pasta do pacote]. Código 0: limpo. 1: violação. 2: pasta inválida.
"""
import ast
import sys
from pathlib import Path

PACKAGE = "evo_pdf"
FORBIDDEN = {"qa": {"layout"}, "layout": {"qa"}, "schemas": {"qa", "layout"}}


def imported_modules(tree, package):
    """Devolve (linha, módulo absoluto) de cada importação. `package` é o pacote do arquivo, em partes."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            yield node.lineno, module
            for alias in node.names:  # cobre `from .. import layout`
                yield node.lineno, f"{module}.{alias.name}"


def check(root):
    problems = []
    for path in sorted(root.rglob("*.py")):
        parts = path.relative_to(root).with_suffix("").parts
        forbidden = FORBIDDEN.get(parts[0], set())
        tree = ast.parse(path.read_text(encoding="utf-8"), str(path))
        for line, module in imported_modules(tree, [PACKAGE, *parts[:-1]]):
            names = module.split(".")
            if names[0] == PACKAGE and len(names) > 1 and names[1] in forbidden:
                problem = f"{path.relative_to(root)}:{line}: {parts[0]} não pode importar {names[1]}"
                if problem not in problems:
                    problems.append(problem)
    return problems


def main():
    default = Path(__file__).resolve().parents[1] / "src" / PACKAGE
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    if not any(root.rglob("*.py")):
        print(f"check_boundaries: nenhum arquivo Python em {root}")
        return 2
    problems = check(root)
    print("\n".join(problems) if problems else "check_boundaries: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
