"""CSS comum das páginas: as fontes, as cores do tema e as classes que o layout usa."""
from .fetcher import ASSETS
from .theme import PAGE_BACKGROUND, ThemeResult

# (família, peso, arquivo em assets/fonts)
FONT_FACES = (
    ("Oswald", 500, "Oswald-Medium.ttf"),
    ("Oswald", 600, "Oswald-SemiBold.ttf"),
    ("Oswald", 700, "Oswald-Bold.ttf"),
    ("Barlow", 400, "Barlow-Regular.ttf"),
    ("Barlow", 500, "Barlow-Medium.ttf"),
    ("Barlow", 600, "Barlow-SemiBold.ttf"),
)


def font_face_css() -> str:
    return "\n".join(
        f"@font-face{{font-family:'{family}';font-weight:{weight};"
        f"src:url('{(ASSETS / 'fonts' / name).as_uri()}') format('truetype');}}"
        for family, weight, name in FONT_FACES
    )


# Texto na cor da equipe precisa de 4,5 contra o painel (D-18). O painel é um pouco mais claro que o fundo da página,
# contra o qual o tema mede: 4,75 no fundo equivale a 4,5 no painel.
MIN_ACCENT_TEXT = 4.75


def stylesheet(theme: ThemeResult) -> str:
    """As cores ficam só nas variáveis. `theme` já passou por `evaluate_theme`: nada do pedido entra aqui cru.

    A posição do rodapé e a borda da folha entram na conta de `FOOTER_TOP_MM`, em `qa/slack.py`.
    """
    accent_text = "var(--accent)" if theme.accent_on_background >= MIN_ACCENT_TEXT else "var(--txt)"
    return font_face_css() + f"""
:root{{--accent:{theme.accent_hex};--accent-text:{accent_text};--on-accent:{theme.text_color};--ink:{PAGE_BACKGROUND};--panel:#16161A;--line:#2A2A30;--txt:#ECECEC;--muted:#9A9AA2}}
""" + _RULES


# O Barlow do repositório não tem itálico, e o WeasyPrint não o inclina sozinho: `.desc` usa `skewX`.
_RULES = """
@page{size:297mm 210mm;margin:0}
html,body{margin:0;background:var(--ink);color:var(--txt);font-family:'Barlow',sans-serif;font-weight:400;font-size:9.5pt;line-height:1.25}
body{overflow-wrap:anywhere}
.sheet{position:relative;width:297mm;height:210mm;overflow:hidden;break-after:page;box-sizing:border-box;border:2.4mm solid var(--accent);background:var(--ink)}
.topbar{height:9mm;background:linear-gradient(90deg,var(--accent),var(--panel))}
.foot{position:absolute;left:0;right:0;bottom:5.5mm;display:flex;justify-content:space-between;padding:0 12mm;font-size:8pt;line-height:1.2;color:var(--muted)}
.sec{padding:6mm 12mm 4mm}
.kicker{font:600 9pt/1.25 'Barlow';letter-spacing:.2em;color:var(--accent-text);text-transform:uppercase}
h1,h2{font-family:'Oswald',sans-serif;font-weight:600;font-size:24pt;line-height:1.25;margin:1mm 0 2mm}
h2.long{font-size:16pt}
.rule{width:62px;height:3px;background:var(--accent)}
.bloco{background:var(--panel);border:1px solid var(--line);margin:0 12mm 3mm;border-radius:2mm}
.hd{display:flex;gap:4mm;align-items:center;justify-content:space-between;padding:1.6mm 3mm;font:600 10pt/1.3 'Oswald'}
.hd .tag{color:var(--accent-text)}
.desc{padding:0 3mm 1.6mm;font-size:9pt;color:var(--muted);transform:skewX(-9deg)}
.pill{display:inline-block;background:var(--accent);color:var(--on-accent);border-radius:3mm;padding:.4mm 2.5mm;font:600 8.5pt/1.25 'Barlow'}
table.tbl{width:100%;border-collapse:collapse;table-layout:fixed}
.tbl td{padding:1.1mm 3mm;border-top:1px solid var(--line);vertical-align:middle}
.tbl .c-dot{width:1.8mm;padding-right:0}
.tbl .c-mid{width:42%}
.tbl .c-vid{width:32mm;text-align:right}
.dot{display:inline-block;width:1.8mm;height:1.8mm;border-radius:50%;background:var(--accent);vertical-align:middle}
.lbl{font-weight:600;color:var(--accent-text);margin-right:2mm}
.cond{font-size:8.5pt;color:var(--muted)}
.btn{color:var(--accent-text);text-decoration:none;font:500 8.5pt/1.25 'Barlow','DejaVu Sans'}
.note{margin:0 12mm 3mm;font-size:9pt;color:var(--muted)}
.body{margin-bottom:0;font-size:9.5pt;color:var(--txt)}
.cover{box-sizing:border-box;min-height:168mm;margin:6mm 12mm 0;padding:14mm 14mm 12mm;background:var(--accent);color:var(--on-accent);border-radius:2mm}
.cover-team{min-height:84mm;font:600 14pt/1.3 'Barlow'}
.cover-row{display:flex;align-items:flex-end;justify-content:space-between}
.cover-l{width:62%}
.cover-r{width:32%;text-align:right}
.cover-k{font:600 12pt/1.3 'Barlow';letter-spacing:.2em;text-transform:uppercase}
.cover h1{font-weight:700;margin:2mm 0 0}
.xl{font-size:60pt;line-height:1.2}
.lg{font-size:40pt;line-height:1.2}
.md{font-size:28pt;line-height:1.25}
.cover-name{font:600 18pt/1.3 'Oswald'}
.cover-period{font:500 12pt/1.3 'Barlow';margin-top:1mm}
.cols{display:flex;justify-content:space-between}
.cols .sec{padding:6mm 0 4mm}
.col-l{width:40%}
.col-r{width:54%}
.idx{display:flex;border-bottom:1px solid var(--line);padding:2mm 0;font-size:11pt}
.idx-l{width:32%;margin-right:4mm;flex:none;font-weight:600;color:var(--accent-text)}
.summary{font-size:11pt;margin:0 0 4mm}
.cards{display:flex;flex-wrap:wrap;justify-content:space-between}
.card{box-sizing:border-box;width:48.5%;background:var(--panel);border-left:1mm solid var(--accent);padding:2.5mm 3.5mm;margin-bottom:3mm}
.card-t{font:600 10pt/1.3 'Oswald';color:var(--muted)}
.box{background:var(--panel);border:1px solid var(--line);border-radius:2mm;padding:2.5mm 3.5mm}
.box ul{margin:1mm 0 0;padding-left:4mm}
.box li{margin-bottom:.8mm}
.dense,.dense .idx,.dense .summary{font-size:8.5pt}
.subtitle{margin:0 0 3mm;font-size:9pt;color:var(--muted)}
.grid td{padding:.33em .9em}
.grid.tight td{padding:.14em .9em;line-height:1.15}
.grid th{padding:.4em .9em;text-align:left;font-family:'Oswald';font-weight:600;color:var(--accent-text);border-bottom:.6mm solid var(--accent)}
.lines td{height:11mm;box-sizing:border-box;padding:0;border-top:0;border-bottom:1px solid #8A8A92;border-right:1px solid #C9C9CF;background:#F7F7F8}
.lines td:last-child{border-right:0}
.lines th:first-child{width:44%}
"""
