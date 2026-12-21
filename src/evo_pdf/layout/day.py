from ..escape import esc
from ..schemas import Block, Day, DayPage, PageInfo, Row, WeekPayload
from ..theme import ThemeResult
from .common import heading, video_url


def _row(row: Row, video_base_url: str) -> str:
    label = f'<span class="lbl">{esc(row.label)}</span>' if row.label else ""
    cond = f'<span class="cond">{esc(row.cond)}</span>' if row.cond else ""
    # Com `scheme`, a observação fica embaixo do nome: ela nunca some da página.
    below = f"<div>{cond}</div>" if row.scheme and cond else ""
    middle = f'<span class="pill">{esc(row.scheme)}</span>' if row.scheme else cond
    link = ""
    if row.video_query:
        link = f'<a class="btn" href="{esc(video_url(video_base_url, row.video_query))}">▶ Abrir vídeo</a>'
    return (f'<tr><td class="c-dot"><span class="dot"></span></td><td>{label}{esc(row.name)}{below}</td>'
            f'<td class="c-mid">{middle}</td><td class="c-vid">{link}</td></tr>')


def _block(block: Block, video_base_url: str) -> str:
    badge = f'<span class="pill">{esc(block.badge)}</span>' if block.badge else ""
    description = f'<div class="desc">{esc(block.description)}</div>' if block.description else ""
    rows = "".join(_row(row, video_base_url) for row in block.rows)
    table = f'<table class="tbl"><tbody>{rows}</tbody></table>' if rows else ""
    return (f'<div class="bloco{" warmup" if block.warmup else ""}">'
            f'<div class="hd"><span><span class="tag">{esc(block.tag)}</span> · {esc(block.name)}</span>{badge}</div>'
            f"{description}{table}</div>")


def build(payload: WeekPayload, theme: ThemeResult, day: Day, page: DayPage,
          day_index: int, part_index: int, parts: int) -> tuple[str, PageInfo]:
    kicker = f"{day.label} · {page.part_label}" if page.part_label else day.label
    blocks = "".join(_block(block, payload.video_base_url) for block in page.blocks)
    # A nota é do dia: com duas ou três partes, ela sai só na última.
    note = f'<div class="note">{esc(day.note)}</div>' if day.note and part_index == parts - 1 else ""
    info = PageInfo(
        "day", day_index,
        rows=sum(len(block.rows) for block in page.blocks if not block.warmup),
        video_rows=sum(1 for block in page.blocks for row in block.rows if row.video_query),
    )
    # Nos dias curtos, destaque a carga e dê mais espaço aos links sem apertar os dias cheios.
    rows = [row for block in page.blocks for row in block.rows]
    if (len(page.blocks) <= 3 and len(rows) <= 6
            and all(not b.description and len(b.name) + len(b.tag) <= 60 for b in page.blocks)
            and all(not r.cond and len(r.name) + len(r.label or "") <= 40 and len(r.scheme or "") <= 40 for r in rows)):
        blocks = f'<div class="short-day">{blocks}</div>'
    return heading(kicker, day.title) + blocks + note, info
