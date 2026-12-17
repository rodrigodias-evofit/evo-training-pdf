"""Do pedido validado ao PDF com o relatório de QA. É o único módulo que usa `layout` e `qa` juntos."""
import asyncio
import base64
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from weasyprint import HTML

from . import layout, qa
from .fetcher import safe_fetcher
from .schemas import PageInfo, Payload, QaReport, WeekPayload, WodPayload
from .theme import ThemeResult, evaluate_theme

MAX_WAITING = 4
WOD_BOTTOM_MM = 8.0  # sobra que fica embaixo da página do WOD; o resto vira espaço entre as linhas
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
    html = layout.common.document(payload.cover.title, payload.theme.team_name, theme, [html for html, _ in pages])
    return html, [info for _, info in pages]


def build_wod_html(payload: WodPayload, theme: ThemeResult, size: float, extra: float = 0.0) -> tuple[str, list[PageInfo]]:
    html, info = layout.wod.build(payload, theme, size, extra)
    return layout.common.document(payload.wod.title, payload.theme.team_name, theme, [html], layout.wod.RULES), [info]


def _draw(html: str, infos: list[PageInfo], expected_pages: int) -> tuple:
    """Desenha e mede. Devolve o documento, a folga de cada folha e os problemas de página, folga e texto."""
    source = HTML(string=html, url_fetcher=safe_fetcher)
    doc = source.render()
    sheets = list(source.etree_element.iter("section"))
    groups = qa.pages.group_by_sheet(doc.pages, sheets)

    problems = qa.pages.check_count(len(doc.pages), expected_pages)
    slack = [qa.pages.sheet_slack_mm(group) for group in groups]
    problems += qa.pages.check_slack(slack, infos)
    return doc, slack, qa.pages.merge_overflow(problems + qa.pages.check_text(groups, sheets))


def _result(payload: Payload, theme: ThemeResult, infos: list[PageInfo], doc, slack: list[float], problems: list[dict]) -> dict:
    """Junta as checagens de linhas, tema e links e monta a resposta. Com reprovação, o PDF não sai."""
    lines = qa.lines.count(infos)
    problems = problems + qa.lines.check(lines)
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


def render_week(payload: WeekPayload) -> dict:
    theme = evaluate_theme(payload.theme.accent_hex)
    html, infos = build_html(payload, theme)
    return _result(payload, theme, infos, *_draw(html, infos, payload.expected.pages))


def render_wod(payload: WodPayload) -> dict:
    """Uma página, com a maior letra que passa nas medidas. Se nem a menor passa, sai a reprovação da menor."""
    theme = evaluate_theme(payload.theme.accent_hex)

    def draw(size: float, extra: float = 0.0) -> tuple:
        html, infos = build_wod_html(payload, theme, size, extra)
        return infos, *_draw(html, infos, payload.expected.pages)

    sizes = layout.wod.sizes(payload)
    if sum(len(block.rows) for block in payload.wod.blocks) > qa.lines.MAX_FAIL:
        sizes = sizes[-1:]  # o pedido já está reprovado: um desenho basta para o relatório
    best = None
    low, high = 0, len(sizes) - 1
    while low <= high:  # busca binária: no máximo 4 desenhos para as 13 letras
        middle = (low + high) // 2
        drawn = draw(sizes[middle])
        if drawn[-1]:
            low = middle + 1
        else:
            best, high = (sizes[middle], drawn), middle - 1
    if best:
        size, drawn = best
        extra = layout.wod.air(payload, size, drawn[2][0] - WOD_BOTTOM_MM)
        spaced = draw(size, extra) if extra else drawn
        drawn = drawn if spaced[-1] else spaced
    return _result(payload, theme, *drawn)


async def _run(draw: Callable[[Payload], dict], payload: Payload) -> dict:
    """Espera a vez na fila. A vaga só volta quando o desenho termina, mesmo que o cliente desista antes."""
    if not _slots.acquire(blocking=False):
        raise Busy
    try:
        future = _executor.submit(draw, payload)
    except BaseException:
        _slots.release()
        raise
    future.add_done_callback(lambda _: _slots.release())
    return await asyncio.wrap_future(future)


async def run_week(payload: WeekPayload) -> dict:
    return await _run(render_week, payload)


async def run_wod(payload: WodPayload) -> dict:
    return await _run(render_wod, payload)
