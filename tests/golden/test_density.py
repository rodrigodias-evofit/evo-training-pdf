"""Linhas por página, folga e a prova de que cada checagem de posição reprova um caso feito para falhar."""
from xml.etree import ElementTree

import pytest
from conftest import example, post_week, with_days
from weasyprint import HTML

from evo_pdf import css, qa, render
from evo_pdf.fetcher import safe_fetcher
from evo_pdf.schemas import PageInfo, WeekPayload
from evo_pdf.theme import evaluate_theme

SCHEME_46 = "4x10 por lado · 60 s · 500 m · 20 cal · 100 kg"
SCHEME_80 = "12x10 por lado · 120 s · 1000 m · 250 cal · 102,5% do 1RM · cadência 3-1-1 firme"
PHRASE = "Força e condição com técnica limpa, descanso entre as séries e atenção ao ritmo da semana de treino do aluno. "
DAY_PAGE = 3  # depois da capa e do índice


def text(size: int) -> str:
    return (PHRASE * 2)[:size - 1] + "x"


def row(**changes) -> dict:
    return {"label": None, "name": "Agachamento", "scheme": "4x8", "cond": None, "video_query": "agachamento execucao", **changes}


def block(rows: list[dict], warmup: bool = False, description: str | None = None) -> dict:
    return {"tag": "Força", "name": "Bloco", "badge": None, "description": description, "warmup": warmup, "rows": rows}


def day(*pages: list[dict], note: str | None = None) -> dict:
    return {"label": "Dia 1", "title": "Treino", "note": note,
            "pages": [{"part_label": f"Parte {i}", "blocks": blocks} for i, blocks in enumerate(pages, start=1)]}


def rows_in_two_blocks(count: int, **changes) -> list[dict]:
    rows = [row(**changes)] * count
    return [block(rows[:count // 2]), block(rows[count // 2:])]


def draw(payload: dict) -> dict:
    return render.render_week(WeekPayload.model_validate(payload))


def failed(result: dict) -> dict[tuple, str]:
    """Os problemas de uma reprovação. Confere também que ela nunca leva o PDF."""
    assert result["status"] == "qa_failed" and result["qa"]["ok"] is False
    assert "pdf_base64" not in result
    return {(p["code"], p["page"]): p["detail"] for p in result["qa"]["problems"]}


def slack_of(result: dict, page: int = DAY_PAGE) -> float:
    return next(s["mm"] for s in result["qa"]["slack"] if s["page"] == page)


# Linhas


def test_dia_com_17_linhas_reprova_e_dividido_em_dois_passa(client):
    payload = example("week-dense")
    result = post_week(client, payload).json()
    assert failed(result) == {("LINES_OVER_LIMIT", DAY_PAGE): "17 linhas; o máximo é 13"}
    first, second = payload["days"][0]["pages"][0]["blocks"]
    assert (len(first["rows"]), len(second["rows"])) == (9, 8)
    assert draw(with_days([day([first], [second])]))["status"] == "ok"


@pytest.mark.parametrize("count, status, warnings", [
    (11, "ok", []),
    (12, "ok", []),
    (13, "ok", [{"code": "LINES_NEAR_LIMIT", "page": DAY_PAGE, "detail": "13 linhas; acima de 12 é aviso"}]),
    (14, "qa_failed", []),
])
def test_limite_de_linhas_sem_contar_o_aquecimento(count, status, warnings):
    result = draw(with_days([day([block([row()] * 2, warmup=True), *rows_in_two_blocks(count)])]))
    assert result["status"] == status, result["qa"]["problems"]
    assert result["qa"]["movement_lines"] == [{"page": DAY_PAGE, "rows": count}]
    assert result["qa"]["warnings"] == warnings


# Folga


def test_folga_acompanha_o_numero_de_linhas():
    slack = {n: slack_of(draw(with_days([day(rows_in_two_blocks(n))]))) for n in (10, 12, 13)}
    assert slack[12] == pytest.approx(55, abs=6)  # medida de T-3
    line = slack[12] - slack[13]
    assert 6 < line < 8
    assert slack[10] - slack[12] == pytest.approx(2 * line, abs=0.3)


def almost_full(**changes) -> dict:
    blocks = [block([row(**changes)] * 4, warmup=True), block([row(**changes)] * 6, description="Com calma."),
              block([row(**changes)] * 7)]
    return with_days([day(blocks)])


def test_folga_abaixo_de_3_mm_reprova_so_com_video():
    with_video = draw(almost_full())
    assert 0 <= slack_of(with_video) < 3
    assert list(failed(with_video)) == [("PAGE_SLACK_LOW", DAY_PAGE)]
    without = draw(almost_full(video_query=None))
    assert slack_of(without) == slack_of(with_video)
    assert without["status"] == "ok", without["qa"]["problems"]


@pytest.mark.parametrize("mm, video_rows, codes", [
    (-0.1, 0, ["PAGE_OVERFLOW"]), (-0.1, 1, ["PAGE_OVERFLOW"]), (0.0, 0, []), (0.0, 1, ["PAGE_SLACK_LOW"]),
    (2.9, 1, ["PAGE_SLACK_LOW"]), (3.0, 1, []),
])
def test_limites_da_folga(mm, video_rows, codes):
    assert [p["code"] for p in qa.pages.check_slack([mm], [PageInfo("day", 1, 5, video_rows)])] == codes


# Texto cortado, sobreposto ou fora da página


def test_conteudo_que_abre_outra_pagina_reprova_mesmo_com_a_conta_de_paginas_certa():
    payload = almost_full(video_query=None)
    payload["days"][0]["pages"][0]["blocks"].append({**block([row()] * 3, warmup=True), "name": text(80)})
    payload["expected"] = {"pages": 6, "links": 3}  # o número de páginas que sai, e não o que o desenho pede
    result = draw(payload)
    problems = failed(result)
    assert list(problems) == [("PAGE_OVERFLOW", DAY_PAGE)]
    assert "o conteúdo passou para outra página" in problems["PAGE_OVERFLOW", DAY_PAGE]
    assert slack_of(result) < 0
    assert len(result["qa"]["slack"]) == 5  # uma medida por folha; a referência e o acompanhamento seguem certos
    assert slack_of(result, 4) > 0 and slack_of(result, 5) > 0


@pytest.mark.parametrize("rule, page, reason", [
    (".note{white-space:nowrap;font-size:14pt}", DAY_PAGE, "texto fora da página"),
    (".sec{margin-left:-30mm}", DAY_PAGE, "texto fora da página"),
    (".sec{margin-top:-30mm}", DAY_PAGE, "texto fora da página"),
    (".bloco{margin-bottom:-12mm}", DAY_PAGE, "textos sobrepostos"),
    (".pill{position:relative;left:-60mm}", DAY_PAGE, "textos sobrepostos"),
    (".box li{font-size:40pt}", 2, "texto cortado"),
])
def test_defeito_de_desenho_reprova(monkeypatch, rule, page, reason):
    payload = with_days([day([block([row()] * 3), block([row()] * 3)], note=text(200))], "week-full")
    payload["days"][0]["pages"][0]["blocks"][0]["rows"][0] = row(name=text(60))
    assert draw(payload)["status"] == "ok"
    monkeypatch.setattr(css, "_RULES", css._RULES + rule)
    assert reason in failed(draw(payload))["PAGE_OVERFLOW", page]


def test_texto_que_nao_foi_desenhado_reprova():
    """Sem depender da folga: o texto entrou na folha e não está em nenhuma caixa."""
    html, _ = render.build_html(WeekPayload.model_validate(example("week-ok")), evaluate_theme("#1F6FEB"))
    source = HTML(string=html, url_fetcher=safe_fetcher)
    doc, sheets = source.render(), list(source.etree_element.iter("section"))
    groups = qa.pages.group_by_sheet(doc.pages, sheets)
    assert qa.pages.check_text(groups, sheets) == []
    ElementTree.SubElement(sheets[3], "p").text = "Última nota"
    assert qa.pages.check_text(groups, sheets) == [
        {"code": "PAGE_OVERFLOW", "page": 4, "detail": "texto cortado: 10 letras não couberam"}]


def test_um_estouro_por_pagina_com_todos_os_motivos():
    a, b = ({"code": "PAGE_OVERFLOW", "page": 3, "detail": d} for d in ("um", "dois"))
    other = {"code": "PAGE_OVERFLOW", "page": 4, "detail": "três"}
    assert qa.pages.merge_overflow([a, other, b]) == [{**a, "detail": "um; dois"}, other]


# Textos no tamanho máximo


@pytest.mark.parametrize("scheme", [SCHEME_46, SCHEME_80], ids=len)
def test_scheme_longo_cabe_em_13_linhas(scheme):
    result = draw(with_days([day(rows_in_two_blocks(13, scheme=scheme))]))
    assert result["status"] == "ok", result["qa"]["problems"]
    assert slack_of(result) >= 0


def test_nome_longo_quebra_a_linha_e_nao_encosta_em_nada():
    rows = [row(name=text(200), label=text(40), scheme=SCHEME_80, cond=text(200)), row(name="Agachamento" * 18, scheme="W" * 80)]
    result = draw(with_days([day([{**block(rows, description=text(200)), "tag": text(80), "name": "W" * 80, "badge": "W" * 40}])]))
    assert result["status"] == "ok", result["qa"]["problems"]


def test_paginas_fixas_com_o_texto_maximo_cabem():
    payload = with_days([{**d, "label": text(80), "title": text(80)} for d in example("week-ok")["days"] * 2 + [day([block([row()])])]])
    payload["theme"]["team_name"] = text(80)
    payload["cover"] = dict.fromkeys(payload["cover"], text(80))
    payload["index_page"] = {"summary": text(200), "cards": [{"title": text(80), "text": text(200)}] * 4, "changes": [text(200)] * 6}
    payload["reference_page"] = {"title": text(80), "subtitle": text(200), "columns": [text(80)] * 5, "rows": [[text(80)] * 5] * 30}
    payload["tracking_page"] = {"title": text(80), "subhead": text(200), "lines": 13}
    result = draw(payload)
    assert result["status"] == "ok", result["qa"]["problems"]
    assert [s["page"] for s in result["qa"]["slack"]] == list(range(1, 12))
    assert all(slack_of(result, page) >= 0 for page in (1, 2, 10, 11)), result["qa"]["slack"]


@pytest.mark.parametrize("page, field", [(4, "reference_page"), (5, "tracking_page")])
def test_folga_das_paginas_fixas_e_medida(monkeypatch, page, field):
    """Sem a classe medida, a folga seria a da página vazia (198,6 mm), e o corte passaria em silêncio."""
    monkeypatch.setattr(css, "_RULES", css._RULES + ".grid td{height:30mm}")
    payload = with_days([day([block([row()])])])
    payload["reference_page"]["rows"] *= 10
    problems = failed(draw(payload))
    assert "estouro de" in problems["PAGE_OVERFLOW", page], field


@pytest.mark.parametrize("rows", [1, 10, 20, 30])
@pytest.mark.parametrize("columns", [2, 3, 5])
def test_tabela_de_referencia_comum_cabe(rows, columns):
    payload = with_days([day([block([row()])])])
    payload["reference_page"].update(columns=["Exercício", "Marca (kg)", "Data", "Origem", "Situação"][:columns],
                                     rows=[["Levantamento terra romeno", "102,5", "01/12/2026", "Teste", "Atual"][:columns]] * rows)
    result = draw(payload)
    assert result["status"] == "ok", result["qa"]["problems"]
