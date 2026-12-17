import pytest
from weasyprint import HTML

from evo_pdf.fetcher import safe_fetcher
from evo_pdf.qa.slack import FOOTER_TOP_MM, page_slack_mm

CORES = ["#1F6FEB", "#E5484D"]


def page_html(block_mm: float, bg: str) -> str:
    return f"""<html><head><style>
      @page {{ size: 297mm 210mm; margin: 0 }}
      body {{ margin: 0; background: {bg} }}
      .bloco {{ height: {block_mm}mm; background: #222 }}
    </style></head><body><div class="bloco"></div></body></html>"""


def slack(html: str) -> float:
    return page_slack_mm(HTML(string=html, url_fetcher=safe_fetcher).render().pages[0])


@pytest.mark.parametrize("bg", CORES)
def test_folga_de_10_mm(bg):
    assert slack(page_html(188.6, bg)) == pytest.approx(10.0, abs=0.5)


@pytest.mark.parametrize("bg", CORES)
def test_excesso_de_5_mm(bg):
    assert slack(page_html(203.6, bg)) == pytest.approx(-5.0, abs=0.5)


@pytest.mark.parametrize("altura", [188.6, 203.6])
def test_a_cor_nao_muda_a_medida(altura):
    assert slack(page_html(altura, CORES[0])) == slack(page_html(altura, CORES[1]))


def test_texto_que_vaza_de_um_bloco_com_altura_fixa_conta():
    linhas = "<br>".join(["linha"] * 10)
    html = f"""<style>@page {{ size: 297mm 210mm; margin: 0 }} body {{ margin: 0 }}
      .bloco {{ height: 100mm; font-size: 10mm; line-height: 20mm }}</style>
      <div class="bloco">{linhas}</div>"""
    assert slack(html) == pytest.approx(FOOTER_TOP_MM - 200.0, abs=0.5)


def test_elemento_fora_das_classes_de_conteudo_nao_conta():
    html = """<style>@page { size: 297mm 210mm; margin: 0 } body { margin: 0 }
      .bloco { height: 50mm } .rodape { position: absolute; top: 200mm; height: 5mm }</style>
      <div class="bloco"></div><div class="rodape">rodapé</div>"""
    assert slack(html) == pytest.approx(FOOTER_TOP_MM - 50.0, abs=0.5)
