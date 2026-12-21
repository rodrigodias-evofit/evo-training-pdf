"""Página única do treino do dia (WOD).

Rx e Escalada ficam lado a lado, cada um com o nome escrito no alto da coluna: a diferença não depende de cor.
A letra e o espaço entre as linhas mudam com a quantidade de texto. `render.py` mede a página e escolhe os dois.
"""
from ..escape import esc
from ..schemas import PageInfo, WodBlock, WodPayload, WodRow
from ..theme import ThemeResult
from .common import video_url

# Letra da tabela em pt, da maior para a menor. O alto da página e o alto de cada bloco crescem até um limite.
SIZES = (34.0, 28.0, 23.0, 19.0, 16.0, 13.5, 11.5, 10.0, 8.75, 7.75, 7.0, 6.25, 5.75)
MAX_HEAD_PT, MAX_TITLE_PT = 19.0, 46.0
PT_TO_MM = 25.4 / 72
TABLE_W_MM = 267.6
VIDEO_EM = 6.0    # largura da coluna do vídeo
SIDES_EM = 1.6    # espaço dos dois lados de uma célula
ROW_EM = 0.3      # espaço acima e abaixo do texto de uma linha
MAX_AIR_EM = 1.2  # o que esse espaço pode crescer em uma página com pouco texto
LONG_WORD = 25    # palavra maior que isto quebra em qualquer letra
SCALED_PREFIX = "Escalada:"

RULES = f"""
.wod-head{{display:flex;justify-content:space-between;align-items:flex-end;margin:5mm 12mm 4mm}}
.wod-l{{width:60%}}
.wod-r{{width:37%;text-align:right}}
.wod-l h2{{line-height:1.15;margin:.5mm 0 0}}
.wod-r .pill{{font:600 1.25em/1.25 'Oswald';border-radius:2mm;padding:.15em .6em}}
.chip{{display:inline-block;border:1px solid var(--muted);border-radius:2mm;padding:.1em .6em;margin:.45em 0 0 .5em;font-weight:600}}
.wod .bloco{{margin-bottom:.7em}}
.wod .tbl th,.wod .tbl td{{box-sizing:border-box;padding:var(--row) var(--side)}}
.wod .tbl th{{padding-top:.35em;padding-bottom:.35em;text-align:left;vertical-align:bottom;font-family:'Oswald';font-weight:600;color:var(--green-dark);background:var(--tint-green);border-bottom:.4mm solid var(--green)}}
.wod .tbl tbody tr:first-child td{{border-top:0}}
.wod .tbl .c-sc{{border-left:1px solid var(--line)}}
/* Um link partido em duas linhas vira dois links no PDF. */
.wod .btn{{font-size:.9em;white-space:nowrap}}
.wod .mv{{font-weight:500}}
.wod .rx{{font-weight:600;color:var(--blue)}}
.wod .none{{color:var(--muted)}}
.wod .desc{{padding:0;font-size:.9em}}
.wod .split{{font-size:1em;color:var(--txt);margin-bottom:0}}
.split b{{font:600 1em/1.25 'Oswald';margin-right:.5em}}
"""


def _scaled(row: WodRow) -> str:
    """O alto da coluna já diz "Escalada": o prefixo que a API escreve não se repete em cada linha."""
    return (row.scaled or "").removeprefix(SCALED_PREFIX).strip()


def _rows(payload: WodPayload) -> list[WodRow]:
    return [row for block in payload.wod.blocks for row in block.rows]


def _has_video(payload: WodPayload) -> bool:
    return any(row.video_query for row in _rows(payload))


def _word_em(text: str) -> float:
    """Largura aproximada da palavra mais longa, em `em`."""
    return max((sum(0.7 if c.isupper() else 0.56 for c in word) for word in text.split() if len(word) <= LONG_WORD),
               default=0)


def _columns(payload: WodPayload) -> list[tuple[float, float]]:
    """Para o movimento, o Rx e a Escalada: a parte da largura e o `em` da palavra mais longa.

    A parte segue o texto mais longo da coluna, e nenhuma coluna fica com menos de um terço da maior.
    Sem nenhuma versão escalada no treino, a coluna "Escalada" não existe.
    """
    rows = _rows(payload)
    titles = [block.name or "" for block in payload.wod.blocks]
    texts = [[row.name for row in rows], [row.scheme for row in rows], [_scaled(row) for row in rows]]
    if not any(texts[2]):
        del texts[2]
    longest = [max(map(len, column)) for column in texts]
    weights = [max(length, max(longest) / 3, 12) for length in longest]
    words = [max(map(_word_em, column)) for column in (texts[0] + titles, *texts[1:])]
    return [(weight / sum(weights), word) for weight, word in zip(weights, words)]


def sizes(payload: WodPayload) -> tuple[float, ...]:
    """As letras a tentar. Sai da lista a letra que partiria uma palavra no meio; a menor fica sempre."""
    columns, video = _columns(payload), VIDEO_EM if _has_video(payload) else 0

    def whole_words(size: float) -> bool:
        free = TABLE_W_MM / (size * PT_TO_MM) - video
        return all(free * share >= word + SIDES_EM for share, word in columns)

    return tuple(size for size in SIZES[:-1] if whole_words(size)) + SIZES[-1:]


def _row(row: WodRow, video_base_url: str, has_scaled: bool, has_video: bool) -> str:
    cells = f'<td class="mv">{esc(row.name)}</td><td class="rx">{esc(row.scheme)}</td>'
    if has_scaled:
        text = _scaled(row)
        cells += f'<td class="c-sc">{esc(text)}</td>' if text else '<td class="c-sc none">–</td>'
    if has_video:
        link = ""
        if row.video_query:
            link = f'<a class="btn" href="{esc(video_url(video_base_url, row.video_query))}">▶ Vídeo</a>'
        cells += f'<td class="c-vid">{link}</td>'
    return f"<tr>{cells}</tr>"


def _block(block: WodBlock, fallback_name: str, video_base_url: str, widths: list[float], has_video: bool,
           head_pt: float) -> str:
    columns = (("", block.name or fallback_name), ("", "Rx"), ("c-sc", "Escalada"))
    # Em mm, porque o alto do bloco e as linhas têm letras de tamanhos diferentes.
    head = "".join(f'<th class="{css}" style="width:{width:.1f}mm">{esc(name)}</th>'
                   for (css, name), width in zip(columns, widths))
    if has_video:
        head += "<th></th>"  # fica com o resto da largura
    description = ""
    if block.description:
        description = (f'<tr><td colspan="{len(widths) + has_video}"><div class="desc">{esc(block.description)}</div>'
                       "</td></tr>")
    rows = "".join(_row(row, video_base_url, len(widths) == 3, has_video) for row in block.rows)
    return (f'<div class="bloco"><table class="tbl"><thead style="font-size:{head_pt}pt"><tr>{head}</tr></thead>'
            f"<tbody>{description}{rows}</tbody></table></div>")


def _title_pt(title: str, size: float) -> float:
    """O título acompanha a letra da página e diminui quando é longo, para ocupar no máximo duas linhas."""
    return min(10 + 1.3 * size, MAX_TITLE_PT) * (1 if len(title) <= 30 else 0.75 if len(title) <= 80 else 0.5)


def air(payload: WodPayload, size: float, free_mm: float) -> float:
    """Espaço a mais por linha, em `em`, para uma sobra de `free_mm` não ficar toda embaixo."""
    lines = sum(bool(block.description) + len(block.rows) for block in payload.wod.blocks)
    return max(0.0, min(MAX_AIR_EM, free_mm / (2 * lines * size * PT_TO_MM)))


def build(payload: WodPayload, theme: ThemeResult, size: float, extra: float = 0.0) -> tuple[str, PageInfo]:
    """`size` é a letra da tabela em pt, e `extra` é o espaço a mais por linha que `air` calcula."""
    wod, rows, has_video = payload.wod, _rows(payload), _has_video(payload)
    free = TABLE_W_MM - (VIDEO_EM * size * PT_TO_MM if has_video else 0)
    widths = [free * share for share, _ in _columns(payload)]
    head_pt = min(size, MAX_HEAD_PT)
    badge = f'<div><span class="pill">{esc(wod.format_badge)}</span></div>' if wod.format_badge else ""
    chips = "".join(f'<span class="chip">{esc(text)}</span>' for text in (wod.time_cap, wod.modality) if text)
    blocks = "".join(
        _block(block, f"Bloco {n}" if len(wod.blocks) > 1 else "Movimento", payload.video_base_url, widths, has_video,
               head_pt)
        for n, block in enumerate(wod.blocks, start=1)
    )
    split = f'<div class="note split"><b>Divisão</b>{esc(wod.footer_split)}</div>' if wod.footer_split else ""
    html = (f'<div class="wod" style="font-size:{size}pt;--row:{ROW_EM + extra:.3f}em;'
            f'--side:{SIDES_EM / 2 * size * PT_TO_MM:.2f}mm"><div class="wod-head">'
            f'<div class="wod-l"><div class="kicker">Treino do dia</div>'
            f'<h2 style="font-size:{_title_pt(wod.title, size):.1f}pt">{esc(wod.title)}</h2></div>'
            f'<div class="wod-r" style="font-size:{head_pt}pt">{badge}<div>{chips}</div></div></div>'
            f"{blocks}{split}</div>")
    return html, PageInfo("wod", None, rows=len(rows), video_rows=sum(1 for row in rows if row.video_query))
