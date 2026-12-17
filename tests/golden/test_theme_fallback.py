import pytest
from conftest import example, pdf_of, post_week

from evo_pdf import css, render
from evo_pdf.schemas import WeekPayload
from evo_pdf.theme import evaluate_theme


def with_accent(accent: str | None) -> dict:
    payload = example("week-ok")
    payload["theme"]["accent_hex"] = accent
    return payload


def root_variables(accent: str | None) -> dict[str, str]:
    sheet = css.stylesheet(evaluate_theme(accent))
    return dict(item.split(":") for item in sheet.split(":root{")[1].split("}")[0].split(";"))


def test_cor_com_contraste_fica(client):
    qa = post_week(client, example("week-ok")).json()["qa"]
    assert qa["theme"] == {"accent_hex": "#1F6FEB", "fallback": False, "text_on_accent": 4.63, "accent_on_background": 4.1}
    assert qa["problems"] == []


@pytest.mark.parametrize("payload", [example("week-theme-low"), with_accent(None)], ids=["preta", "sem cor"])
def test_cor_ruim_usa_o_neutro_e_o_pdf_sai_com_aviso(client, payload):
    result = post_week(client, payload).json()
    assert result["status"] == "ok" and result["qa"]["ok"] is True
    assert pdf_of(result).startswith(b"%PDF")
    assert (result["qa"]["theme"]["accent_hex"], result["qa"]["theme"]["fallback"]) == ("#6B7280", True)
    assert [p["code"] for p in result["qa"]["problems"]] == ["THEME_FALLBACK"]


def test_aviso_de_cor_nao_esconde_uma_reprovacao(client):
    payload = with_accent(None)
    payload["expected"]["pages"] = 9
    result = post_week(client, payload).json()
    assert result["status"] == "qa_failed" and "pdf_base64" not in result
    assert {p["code"] for p in result["qa"]["problems"]} == {"THEME_FALLBACK", "PAGE_COUNT_MISMATCH"}


@pytest.mark.parametrize("accent, text", [("#1F6FEB", "white"), ("#F4C20A", "black"), ("#000000", "white")])
def test_texto_sobre_o_acento_e_fundo_da_pagina(accent, text):
    variables = root_variables(accent)
    assert variables["--on-accent"] == text
    assert variables["--ink"] == "#101012"
    rules = css.stylesheet(evaluate_theme(accent))
    for selector in (".pill{", ".cover{"):
        rule = rules.split(f"\n{selector}")[1].split("}")[0]
        assert "background:var(--accent)" in rule and "color:var(--on-accent)" in rule


@pytest.mark.parametrize("accent, text", [("#1F6FEB", "var(--txt)"), ("#2E7D32", "var(--txt)"), ("#F4C20A", "var(--accent)")])
def test_texto_pequeno_so_usa_a_cor_da_equipe_quando_ela_e_legivel(accent, text):
    assert root_variables(accent)["--accent-text"] == text


def test_cor_da_equipe_entra_no_html_so_pela_variavel():
    payload = WeekPayload.model_validate(with_accent("#F4C20A"))
    html, _ = render.build_html(payload, evaluate_theme(payload.theme.accent_hex))
    assert html.count("#F4C20A") == 1
