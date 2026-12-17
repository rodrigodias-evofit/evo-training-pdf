"""Do pedido validado ao PDF com o relatório de QA. É o único módulo que usa `layout` e `qa` juntos."""
import asyncio
import base64
import threading
from concurrent.futures import ThreadPoolExecutor

from weasyprint import HTML

from . import layout, qa
from .fetcher import safe_fetcher
from .schemas import PageInfo, QaReport, WeekPayload
from .theme import ThemeResult, evaluate_theme

MAX_WAITING = 4
# Um desenho por vez, para caber em 768 MB. A vaga a mais é a do pedido em execução.
_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="render")
_slots = threading.BoundedSemaphore(1 + MAX_WAITING)


class Busy(Exception):
    """A fila está cheia."""


def build_html(payload: WeekPayload, theme: ThemeResult) -> tuple[str, list[PageInfo]]:
    pages = [layout.cover.build(payload, theme), layout.index.build(payload, theme)]
    for day_index, day in enumerate(payload.days, start=1):
        for part_index, page in enumerate(day.pages):
            pages.append(layout.day.build(payload, theme, day, page, day_index, part_index, len(day.pages)))
    pages.append(layout.table.build(payload, theme))
    pages.append(layout.tracking.build(payload, theme))
    return layout.common.document(payload, theme, [html for html, _ in pages]), [info for _, info in pages]


def render_week(payload: WeekPayload) -> dict:
    theme = evaluate_theme(payload.theme.accent_hex)
    html, infos = build_html(payload, theme)
    source = HTML(string=html, url_fetcher=safe_fetcher)
    doc = source.render()
    sheets = list(source.etree_element.iter("section"))
    groups = qa.pages.group_by_sheet(doc.pages, sheets)

    problems = qa.pages.check_count(len(doc.pages), payload.expected.pages)
    slack = [qa.pages.sheet_slack_mm(group) for group in groups]
    problems += qa.pages.check_slack(slack, infos)
    problems = qa.pages.merge_overflow(problems + qa.pages.check_text(groups, sheets))
    lines = qa.lines.count(infos)
    problems += qa.lines.check(lines)
    if theme.fallback:
        problems.append({"code": "THEME_FALLBACK", "page": None,
                         "detail": "cor da equipe sem contraste; tema neutro aplicado"})
    pdf = doc.write_pdf()
    links = qa.links.count(pdf)
    problems += qa.links.check(links, payload.expected.links)

    ok = all(problem["code"] == "THEME_FALLBACK" for problem in problems)
    report = QaReport(
        ok=ok,
        pages=len(doc.pages),
        links={"expected": payload.expected.links, **links},
        slack=[{"page": i, "mm": round(mm, 1)} for i, mm in enumerate(slack, start=1)],
        movement_lines=lines,
        theme={"accent_hex": theme.accent_hex, "fallback": theme.fallback,
               "text_on_accent": round(theme.text_on_accent, 2),
               "accent_on_background": round(theme.accent_on_background, 2)},
        problems=problems,
        warnings=qa.lines.check_warnings(lines),
    ).model_dump()
    if not ok:
        return {"status": "qa_failed", "qa": report}
    return {"status": "ok", "pdf_base64": base64.b64encode(pdf).decode(), "qa": report}


async def run_week(payload: WeekPayload) -> dict:
    """Espera a vez na fila. A vaga só volta quando o desenho termina, mesmo que o cliente desista antes."""
    if not _slots.acquire(blocking=False):
        raise Busy
    try:
        future = _executor.submit(render_week, payload)
    except BaseException:
        _slots.release()
        raise
    future.add_done_callback(lambda _: _slots.release())
    return await asyncio.wrap_future(future)
