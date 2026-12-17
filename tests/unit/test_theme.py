import json
from pathlib import Path

import pytest

from evo_pdf import theme
from evo_pdf.theme import NEUTRAL_ACCENT, check_accent, evaluate_theme

CONTRACT = json.loads(
    (Path(__file__).resolve().parents[2] / "contract" / "contrast-vectors.json").read_text(encoding="utf-8")
)
VECTORS = CONTRACT["vectors"]


def test_o_contrato_tem_20_cores_e_os_mesmos_limites():
    assert len({v["accent"] for v in VECTORS}) == len(VECTORS) == 20
    assert CONTRACT["background"] == theme.PAGE_BACKGROUND
    assert CONTRACT["minTextOnAccent"] == theme.MIN_TEXT_ON_ACCENT
    assert CONTRACT["minAccentOnBackground"] == theme.MIN_ACCENT_ON_BACKGROUND


@pytest.mark.parametrize("v", VECTORS, ids=lambda v: v["accent"])
def test_vetor_de_contraste(v):
    check = check_accent(v["accent"])
    assert check.accent_hex == v["accent"]
    assert check.text_color == v["textColor"]
    assert check.ok is v["ok"]
    # `abs=0`: sem ele, o pytest somaria uma tolerância absoluta. A regra do contrato é só relativa, de 3%.
    assert check.text_on_accent == pytest.approx(v["textOnAccent"], rel=0.03, abs=0)
    assert check.accent_on_background == pytest.approx(v["accentOnBackground"], rel=0.03, abs=0)


@pytest.mark.parametrize("v", VECTORS, ids=lambda v: v["accent"])
def test_so_a_cor_reprovada_usa_o_neutro(v):
    result = evaluate_theme(v["accent"])
    assert result.fallback is not v["ok"]
    assert result.accent_hex == (v["accent"] if v["ok"] else NEUTRAL_ACCENT)


@pytest.mark.parametrize("cor", [
    None, "", "azul", "#000000", "#FFF", "1F6FEB", "#1F6FEB0", "#1F6FEG", "#1F6FEB\n", " #1F6FEB", "#1_6FEB",
    "#1F6FEB;}body{display:none}",
])
def test_sem_cor_invalida_ou_sem_contraste_usa_o_neutro(cor):
    result = evaluate_theme(cor)
    neutral = check_accent("#6B7280")
    assert result.fallback is True
    assert result.accent_hex == "#6B7280"
    # O texto e as razões são os do neutro, e não os da cor recusada.
    assert (result.text_color, result.text_on_accent, result.accent_on_background) == (
        neutral.text_color, neutral.text_on_accent, neutral.accent_on_background)


@pytest.mark.parametrize("cor", ["#1F6FEB", "#1f6feb"])
def test_cor_com_contraste_fica_em_maiusculas(cor):
    result = evaluate_theme(cor)
    assert (result.accent_hex, result.fallback, result.text_color) == ("#1F6FEB", False, "white")


def test_neutral_accent_meets_the_rule_it_stands_in_for():
    assert check_accent(NEUTRAL_ACCENT).ok
