import pytest
from conftest import example, pdf_of, post_week

from evo_pdf.qa import links


def queries(payload: dict) -> list[str]:
    return [row["video_query"].replace(" ", "%20") for day in payload["days"] for page in day["pages"]
            for block in page["blocks"] for row in block["rows"] if row["video_query"]]


@pytest.mark.parametrize("base", [
    "https://www.youtube.com/results?search_query=",
    "https://videos.exemplo.test/busca?idioma=pt&q=",
])
def test_cada_link_usa_a_base_do_corpo(client, base):
    payload = example("week-ok")
    payload["video_base_url"] = base
    result = post_week(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    # A lista inteira, na ordem: inclui o aquecimento e não tem link repetido nem a mais.
    assert links.uris(pdf_of(result)) == [base + query for query in queries(payload)]


def test_linha_sem_video_nao_tem_link(client):
    payload = example("week-ok")
    payload["days"][0]["pages"][0]["blocks"][1]["rows"][0]["video_query"] = None
    payload["expected"]["links"] -= 1
    result = post_week(client, payload).json()
    assert result["status"] == "ok"
    assert len(links.uris(pdf_of(result))) == 26


@pytest.mark.parametrize("expected", [0, 26, 28])
def test_conta_de_links_diferente_reprova(client, expected):
    payload = example("week-ok")
    payload["expected"]["links"] = expected
    result = post_week(client, payload).json()
    assert result["status"] == "qa_failed" and "pdf_base64" not in result
    assert result["qa"]["problems"] == [
        {"code": "LINK_COUNT_MISMATCH", "page": None, "detail": f"27 links; esperado {expected}"}]


def test_link_com_entidade_html_reprova(client):
    payload = example("week-ok")
    payload["video_base_url"] = "https://videos.exemplo.test/busca?idioma=pt&amp;q="
    result = post_week(client, payload).json()
    assert result["status"] == "qa_failed" and "pdf_base64" not in result
    assert result["qa"]["links"]["with_entities"] == 27
    assert [p["code"] for p in result["qa"]["problems"]] == ["LINK_HAS_ENTITY"]
