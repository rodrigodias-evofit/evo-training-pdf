"""Página única do WOD: conteúdo mínimo e máximo, links, folga, texto hostil e o que o PDF nunca recebe."""
import copy
import json
import logging
import re
import time

import pytest
from conftest import EXAMPLES, example, page_texts, pdf_of, post_wod
from test_injection import ATTACK, Tags, no_network, replaced, text_paths  # noqa: F401 (`no_network` é fixture)
from test_no_health_fields import FIELDS as HEALTH_FIELDS
from test_no_health_fields import TERMS, object_paths

from evo_pdf import layout, render
from evo_pdf.qa import links, pages
from evo_pdf.schemas import WodPayload
from evo_pdf.theme import evaluate_theme

PHRASE = "Agachamento frontal com barra e pausa embaixo, arremesso alternado com halteres e passada longa sobre a caixa "


def text(size: int) -> str:
    return (PHRASE * 13)[:size - 1] + "x"


def row(**changes) -> dict:
    return {"name": "Wall Ball", "scheme": "21 reps", "video_query": "wall ball execucao", "kind": "reps", "scaled": None, **changes}


def block(rows: list[dict], name: str | None = None, description: str | None = None) -> dict:
    return {"name": name, "description": description, "rows": rows}


def wod(blocks: list[dict], **changes) -> dict:
    """O exemplo com outros blocos e com a conta de links refeita."""
    payload = example("wod")
    payload["wod"].update({"blocks": copy.deepcopy(blocks), **changes})
    payload["expected"]["links"] = sum(1 for b in blocks for r in b["rows"] if r["video_query"])
    return payload


def api_maximum(change=str) -> dict:
    """O maior WOD que a API aceita (HIST-ET-021): 13 movimentos, 5 blocos e cada texto no limite da coluna."""
    big = row(name=change(text(80)), scheme=change("999 reps · 7200 s · 100000 m · 999 cal · " + text(60)),
              video_query="a" * 80 + " execucao", scaled=f"Escalada: {change(text(80))} {change(text(60))}")
    blocks = [block([big] * n, change(text(60)), change(text(200))) for n in (3, 3, 3, 2, 2)]
    split = " · ".join(f"{change(text(80))}: 333 por atleta" for _ in range(13))
    payload = wod(blocks, title=change(text(80)), format_badge="Recuperação · 90 min", time_cap="Cap 119:59", footer_split=split)
    payload["theme"]["team_name"] = text(80)
    return payload


def draw(payload: dict) -> dict:
    return render.render_wod(WodPayload.model_validate(payload))


def failed(result: dict) -> dict[str, str]:
    """Os problemas de uma reprovação. Confere também que ela nunca leva o PDF."""
    assert result["status"] == "qa_failed" and result["qa"]["ok"] is False
    assert "pdf_base64" not in result
    return {p["code"]: p["detail"] for p in result["qa"]["problems"]}


def words(value: str) -> str:
    return "".join(value.split()).upper()


def missing_texts(payload: dict, pdf: bytes) -> list[str]:
    """Os textos do pedido que não estão no PDF. Sem espaço e em maiúsculas, porque a coluna quebra a linha."""
    drawn = words("".join(page_texts(pdf)))
    asked = [payload["theme"]["team_name"]]
    body = payload["wod"]
    asked += [body["title"], body["format_badge"], body["time_cap"], body["modality"], body["footer_split"]]
    for b in body["blocks"]:
        asked += [b["name"], b["description"]]
        for r in b["rows"]:
            asked += [r["name"], r["scheme"], (r["scaled"] or "").removeprefix("Escalada:")]
    return [value for value in asked if value and words(value) not in drawn]


# O exemplo do contrato


@pytest.fixture
def result(client):
    start = time.perf_counter()
    r = post_wod(client, example("wod"))
    assert time.perf_counter() - start < 10
    assert r.status_code == 200
    return r.json()


def test_exemplo_sai_em_uma_pagina_com_dois_links(result):
    qa = result["qa"]
    assert result["status"] == "ok" and qa["ok"] is True
    assert pdf_of(result).startswith(b"%PDF")
    assert qa["pages"] == 1 and len(page_texts(pdf_of(result))) == 1
    assert qa["links"] == {"expected": 2, "actual": 2, "with_entities": 0}
    assert [s["page"] for s in qa["slack"]] == [1]
    assert 3 <= qa["slack"][0]["mm"] < 198.6  # 198,6 mm é a folga de uma página sem nenhuma caixa medida
    assert qa["movement_lines"] == [{"page": 1, "rows": 3}]
    assert (qa["problems"], qa["warnings"]) == ([], [])


def test_texto_do_exemplo(result):
    page = page_texts(pdf_of(result))[0]
    assert missing_texts(example("wod"), pdf_of(result)) == []
    for value in ("Treino Exemplo", "AMRAP 12", "Cap 15 min", "Trio", "Condicionamento", "Corrida no lugar",
                  "7 por atleta", "Equipe Exemplo", "Página 1"):
        assert value in page  # com os espaços: nenhuma palavra foi partida
    assert page.count("Vídeo") == 2


@pytest.mark.parametrize("split", ["7 por atleta", "Dupla: revezam", "Dupla: divisão livre"])
def test_divisao_aparece_no_fim(client, split):
    payload = example("wod")
    payload["wod"]["footer_split"] = split
    page = page_texts(pdf_of(post_wod(client, payload).json()))[0]
    assert f"Divisão {split}" in page


def test_campos_nulos_nao_deixam_rotulo_vazio():
    result = draw(wod([block([row(video_query=None)])], time_cap=None, footer_split=None, format_badge="", modality="Solo"))
    assert result["status"] == "ok", result["qa"]["problems"]
    page = page_texts(pdf_of(result))[0]
    for label in ("Divisão", "Vídeo", "Escalada", "Cap", "None"):
        assert label not in page
    assert "Movimento Rx" in page and "Solo" in page


# Rx e Escalada


def test_rx_e_escalada_tem_o_nome_escrito_em_cada_bloco():
    """A diferença está no texto: quem imprime em preto e branco, ou não vê a cor, continua sabendo qual é qual."""
    blocks = [block([row(scheme="RX-A", scaled="Escalada: ESC-A")], "Um"), block([row(scheme="RX-B")], "Dois")]
    payload = wod(blocks)
    page = page_texts(pdf_of(draw(payload)))[0]
    assert "Um Rx Escalada" in page and "Dois Rx Escalada" in page
    assert page.index("RX-A") < page.index("ESC-A")
    assert "RX-B –" in page  # movimento sem versão escalada tem um traço, e não uma célula vazia
    assert "Escalada: ESC-A" not in page  # o prefixo da API não se repete embaixo do nome da coluna


def test_escalada_sem_o_prefixo_da_api_sai_na_mesma_coluna():
    with_prefix, without = (
        render.build_wod_html(WodPayload.model_validate(wod([block([row(scaled=s)])])), evaluate_theme(None), 10.0)[0]
        for s in ("Escalada: Bola de 6 kg", "Bola de 6 kg"))
    assert with_prefix == without


def test_blocos_sem_nome_recebem_numero():
    page = page_texts(pdf_of(draw(wod([block([row()]), block([row()], "Final")]))))[0]
    assert "Bloco 1 Rx" in page and "Final Rx" in page


# Links


@pytest.mark.parametrize("base", ["https://www.youtube.com/results?search_query=", "https://videos.exemplo.test/busca?idioma=pt&q="])
def test_links_usam_a_base_do_corpo_e_pulam_a_linha_sem_video(client, base):
    payload = example("wod")
    payload["video_base_url"] = base
    result = post_wod(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    assert links.uris(pdf_of(result)) == [base + "wall%20ball%20execucao", base + "remo%20ergometro%20execucao"]


@pytest.mark.parametrize("expected", [0, 1, 3])
def test_conta_de_links_diferente_reprova(client, expected):
    payload = example("wod")
    payload["expected"]["links"] = expected
    assert failed(post_wod(client, payload).json()) == {"LINK_COUNT_MISMATCH": f"2 links; esperado {expected}"}


def test_link_com_entidade_html_reprova(client):
    payload = example("wod")
    payload["video_base_url"] = "https://videos.exemplo.test/busca?idioma=pt&amp;q="
    assert list(failed(post_wod(client, payload).json())) == ["LINK_HAS_ENTITY"]


@pytest.mark.parametrize("size", layout.wod.SIZES)
def test_cada_linha_tem_um_link_so_em_toda_letra(size):
    """Um link partido em duas linhas vira dois links no PDF."""
    model = WodPayload.model_validate(wod([block([row(scaled="6 kg"), row()])]))
    html, infos = render.build_wod_html(model, evaluate_theme("#1F6FEB"), size)
    doc, _, problems = render._draw(html, infos, 1)
    assert problems == []
    assert links.count(doc.write_pdf())["actual"] == 2


# Quantidade de conteúdo


def test_um_movimento_so_usa_a_maior_letra(monkeypatch):
    sizes = []
    build = layout.wod.build
    monkeypatch.setattr(layout.wod, "build", lambda p, t, size, extra=0.0: (sizes.append((size, extra)), build(p, t, size, extra))[1])
    result = draw(wod([block([row(name="Burpee", scheme="100 reps")])], title="Burpee", footer_split=None))
    assert result["status"] == "ok", result["qa"]["problems"]
    assert sizes[-1] == (max(layout.wod.SIZES), layout.wod.MAX_AIR_EM)


@pytest.mark.parametrize("change", [str, str.upper], ids=["minusculas", "maiusculas"])
def test_o_maior_wod_da_api_cabe_em_uma_pagina_com_todo_o_texto(client, change):
    payload = api_maximum(change)
    start = time.perf_counter()
    result = post_wod(client, payload).json()
    assert time.perf_counter() - start < 10
    assert result["status"] == "ok", result["qa"]["problems"]
    assert result["qa"]["pages"] == 1
    assert result["qa"]["links"] == {"expected": 13, "actual": 13, "with_entities": 0}
    assert result["qa"]["slack"][0]["mm"] >= 3
    assert [w["code"] for w in result["qa"]["warnings"]] == ["LINES_NEAR_LIMIT"]
    assert missing_texts(payload, pdf_of(result)) == []


@pytest.mark.parametrize("blocks", [1, 2, 3, 5])
@pytest.mark.parametrize("rows", [1, 2, 5, 8, 13])
def test_wod_comum_de_qualquer_tamanho_passa(blocks, rows):
    if rows < blocks:
        pytest.skip("cada bloco tem pelo menos um movimento")
    counts = [rows // blocks + (i < rows % blocks) for i in range(blocks)]
    names = ["Levantamento terra romeno", "Corrida", "Subida na corda", "Arremesso com halteres", "Remo"]
    payload = wod([block([row(name=names[i % 5], scheme="15 reps · 100 kg", scaled="Escalada: 60 kg" if i % 2 else None)
                          for i in range(n)], "Condicionamento", "Mantenha o ritmo.") for n in counts])
    result = draw(payload)
    assert result["status"] == "ok", result["qa"]["problems"]
    page = page_texts(pdf_of(result))[0]
    assert "Levantamento" in page and page.count("Condicionamento") == blocks  # nenhuma palavra partida
    assert result["qa"]["slack"][0]["mm"] >= 3


def test_conteudo_que_nao_cabe_reprova_e_nao_devolve_pdf(client):
    """Todo campo no limite do contrato, que é maior que o da API. Nada é cortado em silêncio."""
    big = row(name=text(200), scheme=text(200), scaled=text(200))
    payload = wod([block([big] * n, text(200), text(200)) for n in (3, 3, 3, 2, 2)],
                  title=text(200), format_badge=text(200), time_cap=text(200), footer_split=text(1300))
    start = time.perf_counter()
    result = post_wod(client, payload).json()
    assert time.perf_counter() - start < 10
    problems = failed(result)
    assert set(problems) == {"PAGE_COUNT_MISMATCH", "PAGE_OVERFLOW"}
    assert problems["PAGE_COUNT_MISMATCH"] == "2 páginas; esperado 1"
    assert "o conteúdo passou para outra página" in problems["PAGE_OVERFLOW"]
    assert result["qa"]["slack"][0]["mm"] < 0


def test_folga_menor_que_3_mm_reprova_com_video(monkeypatch):
    monkeypatch.setattr(pages, "page_slack_mm", lambda page: 2.9)
    assert failed(draw(example("wod"))) == {"PAGE_SLACK_LOW": "folga de 2.9 mm; mínimo 3 mm"}


def test_espaco_a_mais_que_nao_passa_e_descartado(monkeypatch):
    monkeypatch.setattr(layout.wod, "air", lambda *args: 9.0)
    result = draw(example("wod"))
    assert result["status"] == "ok", result["qa"]["problems"]


@pytest.mark.parametrize("rows, status, warnings", [(12, "ok", []), (13, "ok", ["LINES_NEAR_LIMIT"]), (14, "qa_failed", [])])
def test_limite_de_13_movimentos(client, rows, status, warnings):
    result = post_wod(client, wod([block([row()] * 7), block([row()] * (rows - 7))])).json()
    assert result["status"] == status, result["qa"]["problems"]
    assert [w["code"] for w in result["qa"]["warnings"]] == warnings
    if status != "ok":
        assert failed(result) == {"LINES_OVER_LIMIT": "14 linhas; o máximo é 13"}


def test_17_movimentos_reprovam_pelas_linhas_e_pelo_estouro_so_quando_nao_cabem():
    assert list(failed(draw(wod([block([row()] * 17)])))) == ["LINES_OVER_LIMIT"]
    big = row(name=text(200), scheme=text(200), scaled=text(200))
    blocks = [block([big] * n, text(200), text(200)) for n in (4, 4, 3, 3, 3)]
    assert {"LINES_OVER_LIMIT", "PAGE_OVERFLOW"} <= set(failed(draw(wod(blocks))))


def test_o_maior_corpo_do_contrato_responde_dentro_do_prazo(client):
    """150 movimentos com texto no limite. A API espera 15 s por um WOD."""
    big = row(name=text(200), scheme=text(200), scaled=text(200))
    start = time.perf_counter()
    result = post_wod(client, wod([block([big] * 30, text(200), text(200))] * 5)).json()
    seconds = time.perf_counter() - start
    print(f"\n150 movimentos: {seconds:.1f} s")
    assert "LINES_OVER_LIMIT" in failed(result)
    assert seconds < 15


def test_palavra_sem_espaco_quebra_sem_sair_da_pagina():
    result = draw(wod([block([row(name="W" * 80, scheme="W" * 100, scaled="W" * 140)] * 2, "W" * 60)], title="W" * 80))
    assert result["status"] == "ok", result["qa"]["problems"]


# Cor da equipe


def test_cor_ruim_usa_o_neutro_e_o_pdf_sai_com_aviso():
    payload = example("wod")
    payload["theme"]["accent_hex"] = "#000000"
    result = draw(payload)
    assert result["status"] == "ok"
    assert (result["qa"]["theme"]["accent_hex"], result["qa"]["theme"]["fallback"]) == ("#6B7280", True)
    assert [p["code"] for p in result["qa"]["problems"]] == ["THEME_FALLBACK"]


# Texto hostil e rede


def full() -> dict:
    """Todos os campos de texto preenchidos."""
    return wod([block([row(scaled="6 kg")], "Bloco", "Descrição")])


TEXT_FIELDS = [path for path in text_paths(full()) if path[-1] != "modality"]


def build(payload: dict) -> str:
    model = WodPayload.model_validate(payload)
    return render.build_wod_html(model, evaluate_theme(model.theme.accent_hex), 10.0)[0]


def test_a_lista_tem_todos_os_campos_de_texto():
    assert [path[-1] for path in TEXT_FIELDS] == [
        "team_name", "title", "format_badge", "time_cap", "name", "description", "name", "scheme", "scaled", "footer_split"]


@pytest.mark.parametrize("path", TEXT_FIELDS, ids=lambda p: ".".join(map(str, p)))
def test_cada_campo_passa_pelo_escape(path):
    html = build(replaced(full(), path, ATTACK))
    assert "<script" not in html and "<img" not in html
    assert "&quot;&#x27;&gt;&lt;script&gt;1&lt;/script&gt;&lt;img src=http://e&gt;" in html

    # Nenhum elemento e nenhum atributo a mais que os de um texto comum do mesmo tamanho.
    assert Tags(html).found == Tags(build(replaced(full(), path, "x" * len(ATTACK)))).found


def test_todos_os_campos_atacados_saem_como_texto_e_sem_rede(client, no_network, caplog):  # noqa: F811
    payload = full()
    script = "<script>alert(1)</script> https://exemplo.test/ file:///etc/passwd url(http://exemplo.test/x)"
    for path in TEXT_FIELDS:
        payload = replaced(payload, path, ATTACK if path[0] == "theme" else script)
    with caplog.at_level(logging.DEBUG):
        result = post_wod(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    assert missing_texts(payload, pdf_of(result)) == []
    assert words("".join(page_texts(pdf_of(result)))).count(words(script)) == 9
    # O endereço que a pessoa digita é só texto: o único link é o do vídeo.
    assert links.uris(pdf_of(result)) == ["https://www.youtube.com/results?search_query=wall%20ball%20execucao"]
    assert no_network == []
    assert "BlockedResource" not in caplog.text and "exemplo.test" not in caplog.text


# O que o PDF nunca recebe

PRIVATE = ("athlete_name", "athletes", "athletesMissing", "athletes_missing", "conversions", "cohort_name", "notes", "result")


@pytest.mark.parametrize("path", list(object_paths(full())), ids=lambda p: ".".join(map(str, p)) or "raiz")
@pytest.mark.parametrize("field", HEALTH_FIELDS + PRIVATE)
def test_dado_de_aluno_ou_de_saude_e_recusado_em_todo_nivel(client, path, field):
    payload = full()
    target = payload
    for part in path:
        target = target[part]
    target[field] = "valor"
    r = post_wod(client, payload)
    assert (r.status_code, r.json()) == (422, {"code": "INVALID_PAYLOAD"})


def test_o_contrato_do_wod_so_tem_os_campos_do_treino():
    def names(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "properties":
                    yield from value
                yield from names(value)

    contract = json.loads((EXAMPLES.parent / "pdf-render.v1.schema.json").read_text(encoding="utf-8"))["$defs"]["wod"]
    assert set(names(contract)) == {
        "schema_version", "request_id", "kind", "locale", "file_name", "video_base_url", "expected", "pages", "links", "theme",
        "team_name", "accent_hex", "wod", "title", "format_badge", "time_cap", "modality", "blocks", "footer_split", "name",
        "description", "rows", "scheme", "video_query", "scaled"}


def test_exemplo_e_pagina_nao_falam_de_saude_nem_de_aluno(result):
    for value in (json.dumps(example("wod"), ensure_ascii=False), " ".join(page_texts(pdf_of(result)))):
        assert TERMS.findall(value) == [] and re.findall(r"\balunos?\b", value, re.I) == []
