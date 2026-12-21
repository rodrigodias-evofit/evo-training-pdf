from ..escape import esc
from ..schemas import PageInfo, WeekPayload
from ..theme import ThemeResult
from .common import heading

# Acima desta soma de letras em uma das colunas, a letra normal não cabe na folha.
DENSE_LEFT, DENSE_RIGHT = 500, 900


def build(payload: WeekPayload, theme: ThemeResult) -> tuple[str, PageInfo]:
    page = payload.index_page
    days = "".join(
        f'<div class="idx"><div class="idx-l">{esc(day.label)}</div><div>{esc(day.title)}</div></div>'
        for day in payload.days
    )
    cards = "".join(
        f'<div class="card"><div class="card-t">{esc(card.title)}</div><div>{esc(card.text)}</div></div>'
        for card in page.cards
    )
    changes = "".join(f"<li>{esc(change)}</li>" for change in page.changes)
    left = sum(len(day.label) + len(day.title) for day in payload.days)
    right = len(page.summary) + sum(len(c.title) + len(c.text) for c in page.cards) + sum(map(len, page.changes))
    dense = " dense" if left > DENSE_LEFT or right > DENSE_RIGHT else ""
    if left <= 180 and right <= 280 and len(page.cards) <= 2:
        dense = " short-index"
    html = (
        f'<div class="note body cols{dense}">'
        f'<div class="col-l">{heading(None, "Índice")}{days}</div>'
        f'<div class="col-r">{heading(None, "Resumo da semana")}<p class="summary">{esc(page.summary)}</p>'
        + (f'<div class="cards">{cards}</div>' if cards else "")
        + (f'<div class="box"><div class="card-t">O que mudou</div><ul>{changes}</ul></div>' if changes else "")
        + "</div></div>"
    )
    return html, PageInfo("index", None, 0, 0)
