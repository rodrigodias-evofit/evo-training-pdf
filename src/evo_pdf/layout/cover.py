from ..escape import esc
from ..schemas import PageInfo, WeekPayload
from ..theme import ThemeResult


def build(payload: WeekPayload, theme: ThemeResult) -> tuple[str, PageInfo]:
    cover = payload.cover
    size = "xl" if len(cover.title) <= 24 else "lg" if len(cover.title) <= 48 else "md"
    html = (
        '<div class="note body cover">'
        f'<div class="cover-team">{esc(payload.theme.team_name)}</div>'
        '<div class="cover-row"><div class="cover-l">'
        f'<div class="cover-k">{esc(cover.kicker)}</div><h1 class="{size}">{esc(cover.title)}</h1></div>'
        f'<div class="cover-r"><div class="cover-name">{esc(cover.athlete_name)}</div>'
        f'<div class="cover-period">{esc(cover.period_label)}</div></div></div></div>'
    )
    return html, PageInfo("cover", None, 0, 0)
