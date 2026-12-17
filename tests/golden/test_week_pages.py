import json

import pytest
from conftest import ROUTES, example, page_texts, pdf_of, post_week, with_days

from evo_pdf.main import MAX_BODY


@pytest.fixture
def result(client):
    r = post_week(client, example("week-ok"))
    assert r.status_code == 200
    return r.json()


def test_semana_valida_devolve_o_pdf(result):
    qa = result["qa"]
    assert result["status"] == "ok" and qa["ok"] is True
    assert pdf_of(result).startswith(b"%PDF")
    assert qa["pages"] == 7
    assert qa["links"] == {"expected": 27, "actual": 27, "with_entities": 0}
    assert [s["page"] for s in qa["slack"]] == [1, 2, 3, 4, 5, 6, 7]
    # 198,6 mm é a folga de uma página sem nenhuma caixa medida.
    assert all(0 <= s["mm"] < 198.6 for s in qa["slack"])
    assert qa["movement_lines"] == [{"page": p, "rows": 7} for p in (3, 4, 5)]
    assert (qa["problems"], qa["warnings"]) == ([], [])


def test_texto_de_cada_pagina(result):
    payload, texts = example("week-ok"), page_texts(pdf_of(result))
    assert len(texts) == 7
    for number, text in enumerate(texts, start=1):
        assert f"Página {number}" in text
        assert text.count("Página") == 1
        assert "Equipe Exemplo" in text
    assert "Aluno Exemplo" in texts[0]
    for day, text in zip(payload["days"], texts[2:5], strict=True):
        assert day["label"] in texts[1] and day["title"] in texts[1]
        assert day["title"] in text
        assert day["pages"][0]["blocks"][0]["rows"][0]["name"] in text
        assert text.count("Abrir vídeo") == 9
    assert "Cargas de referência" in texts[5] and "Levantamento terra" in texts[5]
    for column in ("Exercício", "Série", "Carga", "Reps", "RPE"):
        assert column in texts[6]


def strings(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key not in ("request_id", "kind", "locale", "file_name", "video_base_url", "accent_hex", "video_query"):
                yield from strings(value)
    elif isinstance(node, list):
        for value in node:
            yield from strings(value)
    elif isinstance(node, str):
        yield node


def test_todo_texto_do_pedido_aparece_no_pdf(client):
    payload = example("week-full")
    result = post_week(client, payload).json()
    assert result["status"] == "ok"
    # Sem espaço e em maiúsculas: o kicker sai em maiúsculas e com as letras afastadas.
    drawn = "".join("".join(page_texts(pdf_of(result))).split()).upper()
    missing = [text for text in strings(payload) if "".join(text.split()).upper() not in drawn]
    assert missing == []


def test_dia_em_duas_partes_diz_a_parte_e_mostra_a_nota_so_na_ultima(client):
    texts = page_texts(pdf_of(post_week(client, example("week-full")).json()))
    # O kicker tem as letras afastadas: o pypdf lê "P A R T E 1".
    assert "DIA5·PARTE1" in texts[6].replace(" ", "").upper()
    assert "DIA5·PARTE2" in texts[7].replace(" ", "").upper()
    nota = "depois de 10 minutos de pausa"
    assert nota not in texts[6] and nota in texts[7]


@pytest.mark.parametrize("pages", [6, 8])
def test_conta_de_paginas_diferente_reprova(client, pages):
    payload = example("week-ok")
    payload["expected"]["pages"] = pages
    result = post_week(client, payload).json()
    assert result["status"] == "qa_failed" and "pdf_base64" not in result
    assert result["qa"]["ok"] is False
    assert result["qa"]["problems"] == [
        {"code": "PAGE_COUNT_MISMATCH", "page": None, "detail": f"7 páginas; esperado {pages}"}]


def test_bloco_sem_linhas_e_referencia_vazia(client):
    payload = example("week-ok")
    block = {"tag": "Recuperação", "name": "Descanso", "badge": None, "description": "Dia livre.", "warmup": False, "rows": []}
    payload = with_days([{"label": "Dia 1", "title": "Descanso", "note": None,
                          "pages": [{"part_label": None, "blocks": [block]}]}])
    payload["index_page"].update(cards=[], changes=[])
    payload["reference_page"]["rows"] = []
    result = post_week(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    texts = page_texts(pdf_of(result))
    assert "Dia livre." in texts[2]
    assert "Nenhum registro nesta semana." in texts[3]


def test_sem_assinatura_da_401(client):
    body = json.dumps(example("week-ok")).encode()
    assert client.post(ROUTES["week"], content=body).status_code == 401


def test_corpo_de_1_mb_mais_1_byte_da_422(client):
    payload = example("week-ok")
    payload["cover"]["title"] = ""
    payload["cover"]["title"] = "x" * (MAX_BODY + 1 - len(json.dumps(payload)))
    assert len(json.dumps(payload)) == MAX_BODY + 1
    r = post_week(client, payload)
    assert (r.status_code, r.json()) == (422, {"code": "PAYLOAD_TOO_LARGE"})
