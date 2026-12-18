"""Conta de páginas, folga e posição do texto de cada folha.

Quando o conteúdo passa do fim de uma folha de altura fixa, o WeasyPrint 70.0 faz uma de duas coisas, sem aviso: abre
outra página com o resto, ou descarta o resto (`layout/block.py`, "forget overflowing children"). Por isso este módulo
junta as páginas de cada folha e compara o texto que entrou com o texto desenhado, em vez de confiar só na folga. A
folga também não vê o que sai pelos lados nem um texto em cima do outro: `check_text` confere os dois.
"""
from collections import Counter
from collections.abc import Iterable, Iterator

from weasyprint.document import Page
from weasyprint.formatting_structure.boxes import Box

from ..schemas import PageInfo
from .slack import FOOTER_TOP_MM, PAGE_H_MM, PX_TO_MM, page_slack_mm

MIN_SLACK_MM_WITH_VIDEO = 3.0
PAGE_W_MM = 297.0
BORDER_MM = 2.4
# Parte da altura da menor linha que duas linhas podem dividir. Acima disso, as letras se tocam.
MAX_LINE_OVERLAP = 0.35
TOLERANCE_PX = 1.0


def _overflow(page: int, detail: str) -> dict:
    return {"code": "PAGE_OVERFLOW", "page": page, "detail": detail}


def group_by_sheet(pages: Iterable[Page], sheets: list) -> list[list[Page]]:
    """As páginas desenhadas de cada folha, na ordem. O normal é uma página por folha."""
    position = {id(sheet): i for i, sheet in enumerate(sheets)}
    groups = [[] for _ in sheets]
    for page in pages:
        groups[next(position[id(box.element)] for box in _boxes(page._page_box)
                    if id(getattr(box, "element", None)) in position)].append(page)
    return groups


def sheet_slack_mm(group: list[Page]) -> float:
    """Folga da folha. O conteúdo que foi para outra página conta como estouro."""
    return page_slack_mm(group[0]) - sum(FOOTER_TOP_MM - page_slack_mm(page) for page in group[1:])


def check_count(actual: int, expected: int) -> list[dict]:
    if actual == expected:
        return []
    return [{"code": "PAGE_COUNT_MISMATCH", "page": None, "detail": f"{actual} páginas; esperado {expected}"}]


def check_slack(slack: list[float], infos: Iterable[PageInfo]) -> list[dict]:
    out = []
    for i, (mm, info) in enumerate(zip(slack, infos), start=1):
        if mm < 0:
            out.append(_overflow(i, f"estouro de {abs(mm):.1f} mm"))
        elif info.video_rows > 0 and mm < MIN_SLACK_MM_WITH_VIDEO:
            out.append({"code": "PAGE_SLACK_LOW", "page": i, "detail": f"folga de {mm:.1f} mm; mínimo 3 mm"})
    return out


def _boxes(box: Box) -> Iterator[Box]:
    yield box
    for child in getattr(box, "children", ()):
        yield from _boxes(child)


def _text_boxes(page: Page) -> list[Box]:
    return [box for box in _boxes(page._page_box) if getattr(box, "text", "").strip()]


def _characters(text: str) -> Counter:
    """Só os caracteres que se veem, em maiúsculas: o CSS pode mudar a caixa e juntar espaços."""
    return Counter(c for c in text.upper() if c.isprintable() and not c.isspace())


def _outside(boxes: list[Box]) -> bool:
    left, top = BORDER_MM / PX_TO_MM - TOLERANCE_PX, BORDER_MM / PX_TO_MM - TOLERANCE_PX
    right, bottom = (PAGE_W_MM - BORDER_MM) / PX_TO_MM + TOLERANCE_PX, (PAGE_H_MM - BORDER_MM) / PX_TO_MM + TOLERANCE_PX
    return any(b.position_x < left or b.position_y < top
               or b.position_x + b.width > right or b.position_y + b.height > bottom for b in boxes)


def _overlap(boxes: list[Box]) -> bool:
    boxes = sorted(boxes, key=lambda b: b.position_y)
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if b.position_y >= a.position_y + a.height:
                break
            height = min(a.position_y + a.height, b.position_y + b.height) - b.position_y
            width = min(a.position_x + a.width, b.position_x + b.width) - max(a.position_x, b.position_x)
            if width > TOLERANCE_PX and height > MAX_LINE_OVERLAP * min(a.height, b.height):
                return True
    return False


def check_text(groups: list[list[Page]], sheets: list) -> list[dict]:
    """`sheets`: o elemento `<section>` de cada folha, com todo o texto que deveria aparecer."""
    out = []
    for i, (group, sheet) in enumerate(zip(groups, sheets), start=1):
        boxes = [_text_boxes(page) for page in group]
        drawn = "".join(box.text for page in boxes for box in page)
        missing = _characters("".join(sheet.itertext())) - _characters(drawn)
        if len(group) > 1:
            out.append(_overflow(i, "o conteúdo passou para outra página"))
        if missing:
            out.append(_overflow(i, f"texto cortado: {missing.total()} letras não couberam"))
        if any(map(_outside, boxes)):
            out.append(_overflow(i, "texto fora da página"))
        if any(map(_overlap, boxes)):
            out.append(_overflow(i, "textos sobrepostos"))
    return out


def merge_overflow(problems: list[dict]) -> list[dict]:
    """Um `PAGE_OVERFLOW` por página, com todos os motivos: a API mostra uma sugestão por problema."""
    merged: dict = {}
    for problem in problems:
        key = (problem["code"], problem["page"])
        if key in merged:
            merged[key]["detail"] += "; " + problem["detail"]
        else:
            merged[key] = dict(problem)
    return list(merged.values())
