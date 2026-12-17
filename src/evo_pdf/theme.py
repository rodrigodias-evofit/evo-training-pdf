"""Cor da equipe e contraste WCAG. A API usa a mesma fórmula: `contract/contrast-vectors.json` confere os dois lados."""
import re
from dataclasses import dataclass
from typing import Literal

PAGE_BACKGROUND = "#101012"
NEUTRAL_ACCENT = "#6B7280"
MIN_TEXT_ON_ACCENT = 4.5
MIN_ACCENT_ON_BACKGROUND = 3.0

TextColor = Literal["white", "black"]
_HEX = re.compile(r"#[0-9A-Fa-f]{6}")


@dataclass(frozen=True)
class ThemeCheck:
    accent_hex: str
    text_color: TextColor
    text_on_accent: float
    accent_on_background: float
    ok: bool


@dataclass(frozen=True)
class ThemeResult:
    accent_hex: str
    fallback: bool
    text_color: TextColor
    text_on_accent: float
    accent_on_background: float


def _lin(c: int) -> float:
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    n = int(hex_color[1:], 16)
    return 0.2126 * _lin((n >> 16) & 255) + 0.7152 * _lin((n >> 8) & 255) + 0.0722 * _lin(n & 255)


def _ratio(a: float, b: float) -> float:
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def check_accent(hex_color: str) -> ThemeCheck:
    """Mede uma cor já no formato `#RRGGBB`. O texto é branco ou preto, o de maior razão; no empate, branco."""
    accent = luminance(hex_color)
    white, black = _ratio(1.0, accent), _ratio(0.0, accent)
    text_on_accent = max(white, black)
    accent_on_background = _ratio(accent, luminance(PAGE_BACKGROUND))
    return ThemeCheck(
        accent_hex=hex_color.upper(),
        text_color="white" if white >= black else "black",
        text_on_accent=text_on_accent,
        accent_on_background=accent_on_background,
        ok=text_on_accent >= MIN_TEXT_ON_ACCENT and accent_on_background >= MIN_ACCENT_ON_BACKGROUND,
    )


def evaluate_theme(accent_hex: str | None) -> ThemeResult:
    """Sem cor, cor inválida ou sem contraste: acento neutro com `fallback=True`.

    `fullmatch` recusa também a quebra de linha no fim, que `$` aceitaria: o valor devolvido vai para o CSS.
    O neutro cumpre os dois mínimos (3,93 contra o fundo e 4,83 com texto branco); um teste confere isso.
    """
    check = check_accent(accent_hex) if accent_hex is not None and _HEX.fullmatch(accent_hex) else None
    fallback = check is None or not check.ok
    if fallback:
        check = check_accent(NEUTRAL_ACCENT)
    return ThemeResult(check.accent_hex, fallback, check.text_color, check.text_on_accent, check.accent_on_background)
