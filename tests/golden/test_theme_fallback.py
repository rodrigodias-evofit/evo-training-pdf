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


@pytest.mark.parametrize("accent", ["#1F6FEB", "#F4C20A", "#000000", None])
def test_paleta_ginga_preserva_a_identidade_da_equipe_no_cabecalho(accent):
    colors = root_variables(accent)
    assert colors["--masthead"] == "#101012"
    assert colors["--team"] == evaluate_theme(accent).accent_hex
    assert (colors["--paper"], colors["--txt"], colors["--panel"]) == ("#F4F6F1", "#10140F", "#FFFFFF")
    assert (colors["--green"], colors["--yellow"], colors["--blue"]) == ("#0E7A46", "#FFC818", "#1D4FD7")
    rules = css.stylesheet(evaluate_theme(accent))
    assert rules.count("var(--team)") == 1
    for selector, color in ((".team:before", "team"), (".btn", "blue"), (".c-mid .pill", "blue"),
                            (".dot", "green"), (".cover-k", "yellow")):
        assert f"var(--{color})" in rules.split(f"\n{selector}{{")[1].split("}")[0]


def test_contraste_do_texto_no_tema_ginga():
    from evo_pdf.theme import luminance

    for text, bg in (("txt", "paper"), ("muted", "paper"), ("green-dark", "tint-green"),
                     ("blue", "panel"), ("blue", "tint-blue"), ("panel", "green"), ("yellow", "txt")):
        a, b = sorted(luminance(css.GINGA[name]) for name in (text, bg))
        assert (b + 0.05) / (a + 0.05) >= 4.5, (text, bg)


def test_cor_da_equipe_entra_no_html_so_pela_variavel():
    payload = WeekPayload.model_validate(with_accent("#F4C20A"))
    html, _ = render.build_html(payload, evaluate_theme(payload.theme.accent_hex))
    assert html.count("#F4C20A") == 1
