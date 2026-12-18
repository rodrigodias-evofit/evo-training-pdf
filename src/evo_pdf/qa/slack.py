"""Folga entre o fim do conteúdo e o rodapé, em mm. Não depende de cor."""
from weasyprint.document import Page
from weasyprint.formatting_structure.boxes import Box

PX_TO_MM = 25.4 / 96
PAGE_H_MM = 210.0
# Borda da página: 2,4 mm. O rodapé fica a 5,5 mm do fundo e a linha dele tem 3,5 mm de altura.
FOOTER_TOP_MM = PAGE_H_MM - (5.5 + 2.4 + 3.5)   # 198,6 mm
CONTENT_CLASSES = frozenset({"bloco", "tbl", "note"})


def _classes(box: Box) -> set[str]:
    el = getattr(box, "element", None)
    return set((el.get("class") or "").split()) if el is not None else set()


def page_slack_mm(page: Page, footer_top_mm: float = FOOTER_TOP_MM) -> float:
    """Folga = topo do rodapé - base mais baixa das caixas de conteúdo. Negativa = estouro."""
    bottoms: list[float] = []

    def walk(box: Box) -> None:
        if _classes(box) & CONTENT_CLASSES:
            bottoms.append((box.position_y + box.margin_height()) * PX_TO_MM)
        for child in getattr(box, "children", ()):
            walk(child)

    walk(page._page_box)  # API interna do WeasyPrint: por isso a versão é fixa e há o teste test_slack_guard.py
    return footer_top_mm - max(bottoms) if bottoms else footer_top_mm
