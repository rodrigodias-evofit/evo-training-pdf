"""Linhas de exercício por página de dia ou de WOD. O aquecimento não conta: `PageInfo.rows` já o exclui."""
from collections.abc import Iterable

from ..schemas import PageInfo

MAX_WARN, MAX_FAIL = 12, 13


def count(infos: Iterable[PageInfo]) -> list[dict]:
    return [{"page": i, "rows": info.rows} for i, info in enumerate(infos, start=1) if info.kind in ("day", "wod")]


def check(lines: list[dict]) -> list[dict]:
    return [{"code": "LINES_OVER_LIMIT", "page": line["page"],
             "detail": f'{line["rows"]} linhas; o máximo é {MAX_FAIL}'}
            for line in lines if line["rows"] > MAX_FAIL]


def check_warnings(lines: list[dict]) -> list[dict]:
    return [{"code": "LINES_NEAR_LIMIT", "page": line["page"],
             "detail": f'{line["rows"]} linhas; acima de {MAX_WARN} é aviso'}
            for line in lines if MAX_WARN < line["rows"] <= MAX_FAIL]
