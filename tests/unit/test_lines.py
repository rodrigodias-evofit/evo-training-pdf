import pytest

from evo_pdf.qa import lines
from evo_pdf.schemas import PageInfo


def day(rows: int) -> PageInfo:
    return PageInfo("day", 1, rows, 0)


def test_conta_so_as_paginas_de_dia():
    infos = [PageInfo("cover", None, 0, 0), PageInfo("index", None, 0, 0), day(9), day(8), PageInfo("tracking", None, 0, 0)]
    assert lines.count(infos) == [{"page": 3, "rows": 9}, {"page": 4, "rows": 8}]


@pytest.mark.parametrize("rows, reprova, avisa", [(11, False, False), (12, False, False), (13, False, True), (14, True, False)])
def test_limites(rows, reprova, avisa):
    counted = lines.count([day(rows)])
    assert [p["code"] for p in lines.check(counted)] == ["LINES_OVER_LIMIT"] * reprova
    assert [w["code"] for w in lines.check_warnings(counted)] == ["LINES_NEAR_LIMIT"] * avisa


def test_o_problema_diz_a_pagina_e_a_conta():
    assert lines.check([{"page": 4, "rows": 17}]) == [
        {"code": "LINES_OVER_LIMIT", "page": 4, "detail": "17 linhas; o máximo é 13"}]
