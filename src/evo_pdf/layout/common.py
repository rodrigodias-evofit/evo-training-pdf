import urllib.parse

from ..css import stylesheet
from ..escape import esc
from ..schemas import WeekPayload
from ..theme import ThemeResult


def video_url(base: str, query: str) -> str:
    """`base` e `query` já passaram pelo contrato: só `https`, e só letras, números e espaço na busca."""
    return base + urllib.parse.quote(query)


def heading(kicker: str | None, title: str) -> str:
    """O título longo usa letra menor para ficar em uma linha só."""
    size = ' class="long"' if len(title) > 50 else ""
    top = f'<div class="kicker">{esc(kicker)}</div>' if kicker else ""
    return f'<div class="sec">{top}<h2{size}>{esc(title)}</h2><div class="rule"></div></div>'


def footer(team_name: str, number: int) -> str:
    return f'<div class="foot"><span>{esc(team_name)}</span><span>Página {number}</span></div>'


def document(payload: WeekPayload, theme: ThemeResult, pages: list[str]) -> str:
    """Uma `<section class="sheet">` por página. O número da página é a posição na lista."""
    sheets = "".join(
        f'<section class="sheet"><div class="topbar"></div>{footer(payload.theme.team_name, n)}{page}</section>'
        for n, page in enumerate(pages, start=1)
    )
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{esc(payload.cover.title)}</title>'
            f'<style>{stylesheet(theme)}</style></head><body>{sheets}</body></html>')
