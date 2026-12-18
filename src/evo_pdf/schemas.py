"""Tipos do contrato. Equivale a `contract/pdf-render.v1.schema.json`, que é a fonte. Não importa `qa/` nem `layout/`.

Todo modelo recusa campo desconhecido. Não existe campo para dado de saúde.
"""
from dataclasses import dataclass
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

VIDEO_BASE_URL_RE = r"""^https://[^\s"'<>]{1,200}$"""

T80 = Annotated[str, Field(min_length=1, max_length=80)]
T200 = Annotated[str, Field(min_length=1, max_length=200)]
Opt40 = Annotated[str, Field(max_length=40)] | None
Opt80 = Annotated[str, Field(max_length=80)] | None
Opt200 = Annotated[str, Field(max_length=200)] | None
VideoQuery = Annotated[str, Field(pattern=r"^[a-z0-9 ]{3,80} execucao$")] | None


class Strict(BaseModel):
    """`strict`: "7" não vira 7, como no JSON Schema. Campo que aceita nulo continua obrigatório."""
    model_config = ConfigDict(extra="forbid", strict=True)


class Expected(Strict):
    pages: int = Field(ge=1, le=20)
    links: int = Field(ge=0, le=400)


class Theme(Strict):
    team_name: T80
    accent_hex: Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")] | None


class Cover(Strict):
    kicker: T80
    title: T80
    athlete_name: T80
    period_label: T80


class Card(Strict):
    title: T80
    text: T200


class IndexPage(Strict):
    summary: T200
    cards: list[Card] = Field(max_length=4)
    changes: list[T200] = Field(max_length=6)


class Row(Strict):
    label: Opt40
    name: T200
    scheme: Opt80
    cond: Opt200
    video_query: VideoQuery


class Block(Strict):
    tag: T80
    name: T80
    badge: Opt40
    description: Opt200
    warmup: bool
    rows: list[Row] = Field(max_length=30)


class DayPage(Strict):
    part_label: Opt80
    blocks: list[Block] = Field(min_length=1, max_length=8)


class Day(Strict):
    label: T80
    title: T80
    note: Opt200
    pages: list[DayPage] = Field(min_length=1, max_length=3)


class ReferencePage(Strict):
    title: T80
    subtitle: Opt200
    columns: list[T80] = Field(min_length=2, max_length=5)
    rows: list[Annotated[list[Annotated[str, Field(max_length=80)]], Field(max_length=5)]] = Field(max_length=30)

    @model_validator(mode="after")
    def _rows_match_columns(self) -> Self:
        if any(len(row) != len(self.columns) for row in self.rows):
            raise ValueError("cada linha precisa ter uma célula por coluna")
        return self


class TrackingPage(Strict):
    title: T80
    subhead: Opt200
    lines: int = Field(ge=1, le=13)


class WeekPayload(Strict):
    schema_version: int = Field(ge=1, le=1)  # `Literal[1]` aceitaria `true`
    request_id: str = Field(min_length=1, max_length=64)
    kind: Literal["week"]
    locale: Literal["pt-BR"]
    file_name: str = Field(pattern=r"^[A-Za-z0-9_]{1,80}\.pdf$")
    video_base_url: str = Field(pattern=VIDEO_BASE_URL_RE)
    expected: Expected
    theme: Theme
    cover: Cover
    index_page: IndexPage
    days: list[Day] = Field(min_length=1, max_length=7)
    reference_page: ReferencePage
    tracking_page: TrackingPage


class WodExpected(Strict):
    pages: int = Field(ge=1, le=1)
    links: int = Field(ge=0, le=150)


class WodRow(Strict):
    name: T200
    scheme: T200
    video_query: VideoQuery
    kind: Literal["reps", "cond"]
    scaled: Opt200


class WodBlock(Strict):
    name: Opt200
    description: Opt200
    rows: list[WodRow] = Field(min_length=1, max_length=30)


class WodBody(Strict):
    title: T200
    format_badge: str = Field(max_length=200)
    time_cap: Opt200
    modality: Literal["Solo", "Dupla", "Trio"]
    blocks: list[WodBlock] = Field(min_length=1, max_length=5)
    # No trio, a API escreve uma parte por movimento: 13 nomes de 80 letras somam 1.284.
    footer_split: Annotated[str, Field(max_length=1300)] | None


class WodPayload(Strict):
    schema_version: int = Field(ge=1, le=1)
    request_id: str = Field(min_length=1, max_length=64)
    kind: Literal["wod"]
    locale: Literal["pt-BR"]
    file_name: str = Field(pattern=r"^[A-Za-z0-9_]{1,80}\.pdf$")
    video_base_url: str = Field(pattern=VIDEO_BASE_URL_RE)
    expected: WodExpected
    theme: Theme
    wod: WodBody


Payload = Annotated[WeekPayload | WodPayload, Field(discriminator="kind")]


@dataclass(frozen=True)
class PageInfo:
    kind: Literal["cover", "index", "day", "reference", "tracking", "wod"]
    day_index: int | None
    rows: int        # linhas de exercício fora do aquecimento (só em 'day' e 'wod')
    video_rows: int  # linhas com vídeo na página (inclui o aquecimento)


class QaItem(Strict):
    code: str
    page: int | None
    detail: str


class QaLinks(Strict):
    expected: int
    actual: int
    with_entities: int


class QaSlack(Strict):
    page: int
    mm: float


class QaMovementLines(Strict):
    page: int
    rows: int


class QaTheme(Strict):
    accent_hex: str
    fallback: bool
    text_on_accent: float
    accent_on_background: float


class QaReport(Strict):
    ok: bool
    pages: int
    links: QaLinks
    slack: list[QaSlack]
    movement_lines: list[QaMovementLines]
    theme: QaTheme
    problems: list[QaItem]
    warnings: list[QaItem]
