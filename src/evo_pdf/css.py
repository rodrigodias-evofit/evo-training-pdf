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


# Paleta Ginga do aplicativo. A cor personalizada fica restrita ao marcador no fundo
# escuro do cabeçalho, contra o qual a API e o gerador já verificam o contraste.
GINGA = {
    "paper": "#F4F6F1", "panel": "#FFFFFF", "txt": "#10140F", "muted": "#5C675C",
    "line": "#DCE2D8", "guide": "#ABB5A8", "green": "#0E7A46", "green-dark": "#0A5F36",
    "yellow": "#FFC818", "blue": "#1D4FD7", "tint-green": "#DFEDE2", "tint-blue": "#DCE7FB",
}


def stylesheet(theme: ThemeResult) -> str:
    """A borda da folha e a posição do rodapé entram na conta de FOOTER_TOP_MM em qa/slack.py."""
    colors = {**GINGA, "masthead": PAGE_BACKGROUND, "team": theme.accent_hex}
    variables = ";".join(f"--{name}:{value}" for name, value in colors.items())
    return font_face_css() + f"\n:root{{{variables}}}\n" + _RULES


# O Barlow do repositório não tem itálico, e o WeasyPrint não o inclina sozinho: `.desc` usa `skewX`.
_RULES = """
@page{size:297mm 210mm;margin:0}
html,body{margin:0;background:var(--paper);color:var(--txt);font-family:'Barlow',sans-serif;font-weight:400;font-size:9.5pt;line-height:1.25}
body{overflow-wrap:anywhere}
.sheet{position:relative;width:297mm;height:210mm;overflow:hidden;break-after:page;box-sizing:border-box;border:2.4mm solid var(--paper);background:var(--paper)}
.topbar{display:flex;align-items:center;justify-content:space-between;height:9mm;padding:0 12mm;background:var(--masthead);color:var(--panel);border-radius:1.5mm;font:600 9pt/1.2 'Barlow'}
.brand{font:700 10pt/1 'Oswald';letter-spacing:.04em}
.brand:before{content:"";display:inline-block;width:3mm;height:3mm;background:var(--yellow);margin-right:2mm;transform:skewX(-16deg)}
.team:before{content:"";display:inline-block;width:2.4mm;height:2.4mm;border-radius:50%;margin-right:1.8mm;background:var(--team)}
.foot{position:absolute;left:0;right:0;bottom:5.5mm;display:flex;justify-content:space-between;padding:0 12mm;font-size:8pt;line-height:1.2;color:var(--muted)}
.sec{padding:6mm 12mm 4mm}
.kicker{font:600 9pt/1.25 'Barlow';letter-spacing:.2em;color:var(--green-dark);text-transform:uppercase}
h1,h2{font-family:'Oswald',sans-serif;font-weight:600;font-size:24pt;line-height:1.25;margin:1mm 0 2mm}
h2.long{font-size:16pt}
.rule{width:62px;height:3px;background:var(--yellow)}
.bloco{background:var(--panel);border:1px solid var(--txt);overflow:hidden;margin:0 12mm 3mm;border-radius:2mm}
.hd{background:var(--tint-green);display:flex;gap:4mm;align-items:center;justify-content:space-between;padding:1.6mm 3mm;font:600 10pt/1.3 'Oswald'}
.hd .tag{color:var(--green-dark)}
.desc{padding:0 3mm 1.6mm;font-size:9pt;color:var(--muted);transform:skewX(-9deg)}
.pill{display:inline-block;background:var(--green);color:var(--panel);border-radius:3mm;padding:.4mm 2.5mm;font:600 8.5pt/1.25 'Barlow'}
table.tbl{width:100%;border-collapse:collapse;table-layout:fixed}
.tbl td{padding:1.1mm 3mm;border-top:1px solid var(--line);vertical-align:middle}
.tbl .c-dot{width:1.8mm;padding-right:0}
.tbl .c-mid{width:42%}
.c-mid .pill{background:var(--tint-blue);color:var(--blue)}
.tbl .c-vid{width:32mm;text-align:right}
.dot{display:inline-block;width:1.8mm;height:1.8mm;border-radius:50%;background:var(--green);vertical-align:middle}
.short-day .bloco{margin-bottom:5mm}
.short-day .hd{padding:3mm 4mm;font-size:13pt}
.short-day .tbl td{padding-top:4mm;padding-bottom:4mm;font-size:13pt}
.short-day .pill,.short-day .btn{font-size:11pt}
.lbl{font-weight:600;color:var(--green-dark);margin-right:2mm}
.cond{font-size:8.5pt;color:var(--muted)}
.btn{color:var(--blue);text-decoration:none;font:500 8.5pt/1.25 'Barlow','DejaVu Sans'}
.note{margin:0 12mm 3mm;font-size:9pt;color:var(--muted)}
.body{margin-bottom:0;font-size:9.5pt;color:var(--txt)}
.cover{box-sizing:border-box;min-height:168mm;margin:6mm 12mm 0;padding:14mm 14mm 12mm;background:linear-gradient(120deg,var(--txt) 64%,var(--green-dark) 64%,var(--green-dark) 68%,var(--green) 68%,var(--green) 74%,var(--txt) 74%);color:var(--panel);border-radius:4mm;border-right:1.4mm solid var(--yellow);border-bottom:1.4mm solid var(--yellow)}
.cover-team{width:62%;min-height:84mm;font:600 14pt/1.3 'Barlow'}
.cover-row{display:flex;align-items:flex-end;justify-content:space-between}
.cover-l{width:62%}
.cover-r{width:32%;text-align:right}
.cover-k{color:var(--yellow);font:600 12pt/1.3 'Barlow';letter-spacing:.2em;text-transform:uppercase}
.cover h1{font-weight:700;margin:2mm 0 0}
.xl{font-size:60pt;line-height:1.2}
.lg{font-size:40pt;line-height:1.2}
.md{font-size:28pt;line-height:1.25}
.cover-name{font:600 18pt/1.3 'Oswald'}
.cover-period{color:var(--paper);font:500 12pt/1.3 'Barlow';margin-top:1mm}
.cols{display:flex;justify-content:space-between}
.cols .sec{padding:6mm 0 4mm}
.col-l{width:40%}
.col-r{width:54%}
.idx{display:flex;border-bottom:1px solid var(--line);padding:2mm 0;font-size:11pt}
.idx-l{width:32%;margin-right:4mm;flex:none;font-weight:600;color:var(--green-dark)}
.summary{font-size:11pt;margin:0 0 4mm}
.cards{display:flex;flex-wrap:wrap;justify-content:space-between}
.card{border-radius:2mm;box-sizing:border-box;width:48.5%;background:var(--panel);border-left:1mm solid var(--green);padding:2.5mm 3.5mm;margin-bottom:3mm}
.card-t{font:600 10pt/1.3 'Oswald';color:var(--muted)}
.box{background:var(--panel);border:1px solid var(--line);border-radius:2mm;padding:2.5mm 3.5mm}
.box ul{margin:1mm 0 0;padding-left:4mm}
.box li{margin-bottom:.8mm}
.short-index .idx{padding:4mm 0;font-size:13pt}
.short-index .card{padding:4mm;font-size:12pt}
.dense,.dense .idx,.dense .summary{font-size:8.5pt}
.subtitle{margin:0 0 3mm;font-size:9pt;color:var(--muted)}
.grid td{padding:.33em .9em;background:var(--panel)}
.grid.tight td{padding:.14em .9em;line-height:1.15}
.grid th{background:var(--txt);padding:.4em .9em;text-align:left;font-family:'Oswald';font-weight:600;color:var(--panel);border-bottom:.6mm solid var(--yellow)}
.grid:not(.lines) td:nth-child(2){color:var(--blue);font-weight:600}
.lines td{height:11mm;box-sizing:border-box;padding:0;border-top:0;border-bottom:1px solid var(--guide);border-right:1px solid var(--line);background:var(--panel)}
.lines td:last-child{border-right:0}
.lines th:first-child{width:44%}
"""
