"""Página de acompanhamento, para escrever à mão. As colunas são fixas e nenhuma pede dado de saúde.

A área de escrita é clara: caneta não aparece no fundo escuro do resto do documento.
"""
from ..escape import esc
from ..schemas import PageInfo, WeekPayload
from ..theme import ThemeResult
from .common import heading

COLUMNS = ("Exercício", "Série", "Carga", "Reps", "RPE")


def build(payload: WeekPayload, theme: ThemeResult) -> tuple[str, PageInfo]:
    page = payload.tracking_page
    subhead = f'<p class="subtitle">{esc(page.subhead)}</p>' if page.subhead else ""
    columns = "".join(f"<th>{column}</th>" for column in COLUMNS)
    line = "<tr>" + "<td></td>" * len(COLUMNS) + "</tr>"
    html = (f'{heading(None, page.title)}<div class="note body">{subhead}'
            f'<table class="tbl grid lines"><thead><tr>{columns}</tr></thead>'
            f"<tbody>{line * page.lines}</tbody></table></div>")
    return html, PageInfo("tracking", None, 0, 0)
