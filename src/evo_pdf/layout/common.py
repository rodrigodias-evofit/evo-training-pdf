import urllib.parse

from ..css import stylesheet
from ..escape import esc
from ..theme import ThemeResult


def video_url(base: str, query: str) -> str:
    """`base` e `query` já passaram pelo contrato: só `https`, e só letras, números e espaço na busca."""
    return base + urllib.parse.quote(query)


def heading(kicker: str | None, title: str) -> str:
    """O título longo usa letra menor para ficar em uma linha só."""
    size = ' class="long"' if len(title) > 50 else ""
    top = f'<div class="kicker">{esc(kicker)}</div>' if kicker else ""
    return f'<div class="sec">{top}<h2{size}>{esc(title)}</h2><div class="rule"></div></div>'


def footer(title: str, number: int, total: int) -> str:
    return f'<div class="foot"><span>{esc(title)}</span><span>Página {number} / {total}</span></div>'


def document(title: str, team_name: str, theme: ThemeResult, pages: list[str], rules: str = "") -> str:
    """Uma `<section class="sheet">` por página. O número da página é a posição na lista.

    `rules` é o CSS próprio de um tipo de documento. Ele vem do código, nunca do pedido.
    """
    sheets = "".join(
        '<section class="sheet"><div class="topbar"><span class="brand">EVO-TRAINING</span>'
        f'<span class="team">{esc(team_name)}</span></div>{footer(title if n > 1 else '', n, len(pages))}{page}</section>'
        for n, page in enumerate(pages, start=1)
    )
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{esc(title)}</title>'
            f'<style>{stylesheet(theme)}{rules}</style></head><body>{sheets}</body></html>')
