"""Página de referência (marcas e cargas)."""
from math import ceil

from ..escape import esc
from ..schemas import PageInfo, ReferencePage, WeekPayload
from ..theme import ThemeResult
from .common import heading

# Letra em pt, espaço acima e abaixo do texto em `em` e altura da linha em `em`. Os dois últimos repetem `css.py`.
SIZES = ((9.5, 0.33, 1.25), (8.5, 0.33, 1.25), (8.5, 0.14, 1.15), (7.5, 0.14, 1.15),
         (6.5, 0.14, 1.15), (5.5, 0.14, 1.15), (5.0, 0.14, 1.15))
PT_TO_MM = 25.4 / 72
TABLE_W_MM, TABLE_H_MM = 268.0, 145.0
CHAR_EM = 0.52  # largura média de uma letra do Barlow


def _size(page: ReferencePage) -> tuple[float, bool]:
    """A maior letra em que a tabela cabe, por estimativa. Quem confirma que coube é a QA, com a medida real."""
    if len(page.rows) <= 6 and len(page.columns) <= 3 and all(len(cell) <= 32 for row in page.rows for cell in row):
        return 13.0, False
    for size, padding, line in SIZES:
        em = size * PT_TO_MM
        chars = (TABLE_W_MM / len(page.columns) - 1.8 * em) / (CHAR_EM * em)
        height = sum(
            max(ceil(len(cell) / chars) or 1 for cell in row) * line + 2 * padding for row in page.rows) * em
        if height <= TABLE_H_MM:
            break
    return size, padding < 0.33


def build(payload: WeekPayload, theme: ThemeResult) -> tuple[str, PageInfo]:
    page = payload.reference_page
    subtitle = f'<p class="subtitle">{esc(page.subtitle)}</p>' if page.subtitle else ""
    columns = "".join(f"<th>{esc(column)}</th>" for column in page.columns)
    rows = "".join("<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>" for row in page.rows)
    if not rows:
        rows = f'<tr><td colspan="{len(page.columns)}">Nenhum registro nesta semana.</td></tr>'
    size, tight = _size(page)
    html = (f'{heading(None, page.title)}<div class="note body">{subtitle}'
            f'<table class="tbl grid{" tight" if tight else ""}" style="font-size:{size}pt">'
            f"<thead><tr>{columns}</tr></thead><tbody>{rows}</tbody></table></div>")
    return html, PageInfo("reference", None, 0, 0)
