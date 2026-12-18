"""Desenho das páginas. Não importa `qa/`. Todo texto do pedido passa por `esc()`; nenhuma função aceita HTML pronto."""
from . import common, cover, day, index, table, tracking, wod

__all__ = ["common", "cover", "day", "index", "table", "tracking", "wod"]
