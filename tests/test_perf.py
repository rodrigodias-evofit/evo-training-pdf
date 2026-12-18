"""Tempo, memória, página A4 e QA, no contêiner de 768 MB sem rede. Rode com `-s` para ver a medida.

- TP-6: 10 páginas em até 30 s.
- Critério 13 da HIST-ET-028: semana de 7 dias com 40 exercícios em até 30 s e WOD em até 10 s, pela rota assinada.
A medida registrada na imagem `runtime` fica em docs/desempenho.md (scripts/medir_pdf.py).
"""
import copy
import importlib.util
import time
from pathlib import Path

import pytest
from conftest import EXAMPLES, example, pdf_of, post_week, post_wod, with_days

PEAK = Path("/sys/fs/cgroup/memory.peak")
MAX_SECONDS, MAX_MB = 30, 700
MAX_WEEK_S, MAX_WOD_S = 30.0, 10.0
RUNS = 3

_spec = importlib.util.spec_from_file_location("medir_pdf", Path(__file__).resolve().parents[1] / "scripts" / "medir_pdf.py")
medir = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(medir)


def ten_pages() -> dict:
    """Capa, índice, 6 dias com 13 linhas, referência e acompanhamento."""
    full = example("week-full")
    days = [copy.deepcopy(full["days"][1]) for _ in range(6)]
    return with_days(days, "week-full")


def _peak_mb() -> int | None:
    return round(int(PEAK.read_text()) / 2**20) if PEAK.exists() else None


def test_dez_paginas_dentro_do_tempo_e_da_memoria(client):
    seconds, peaks = [], []
    for i in range(3):
        payload = {**ten_pages(), "request_id": f"medida-{i}"}
        start = time.perf_counter()
        result = post_week(client, payload).json()
        seconds.append(time.perf_counter() - start)
        assert result["status"] == "ok", result["qa"]["problems"]
        assert result["qa"]["pages"] == 10
        if PEAK.exists():
            peaks.append(_peak_mb())
    print(f"\n10 páginas: {[round(s, 2) for s in seconds]} s; pico de memória: {[round(p) for p in peaks]} MB")
    assert max(seconds) < MAX_SECONDS
    if not peaks:
        pytest.skip("sem memory.peak: só o tempo foi medido")
    assert max(peaks) < MAX_MB


def _assert_a4_and_qa(result: dict, pages: int) -> None:
    """A saída passa em todas as regras do QA (nenhum problema, nem aviso de tema) e toda página é A4."""
    assert result["status"] == "ok", result["qa"]["problems"]
    assert result["qa"]["ok"] is True
    assert result["qa"]["problems"] == []
    assert result["qa"]["pages"] == pages
    sizes = medir.page_sizes(pdf_of(result))
    assert len(sizes) == pages
    assert all(map(medir.is_a4, sizes)), sizes


def test_carga_da_semana_tem_7_dias_e_40_exercicios():
    payload = medir.week_payload(EXAMPLES)
    assert len(payload["days"]) == 7
    assert medir.exercises(payload) == 40
    assert payload["expected"]["pages"] == 11


def test_semana_de_7_dias_com_40_exercicios_em_ate_30_s(client):
    seconds = []
    for i in range(RUNS):
        payload = medir.week_payload(EXAMPLES, f"semana-7-dias-{i}")
        start = time.perf_counter()
        result = post_week(client, payload).json()
        seconds.append(time.perf_counter() - start)
        _assert_a4_and_qa(result, payload["expected"]["pages"])
        assert result["qa"]["links"]["actual"] == payload["expected"]["links"]
    print(f"\nsemana de 7 dias e 40 exercícios: {[round(s, 2) for s in seconds]} s; pico: {_peak_mb()} MB")
    assert max(seconds) <= MAX_WEEK_S


def test_wod_em_ate_10_s(client):
    seconds = []
    for i in range(RUNS):
        payload = medir.wod_payload(EXAMPLES, f"wod-12-linhas-{i}")
        start = time.perf_counter()
        result = post_wod(client, payload).json()
        seconds.append(time.perf_counter() - start)
        _assert_a4_and_qa(result, 1)
        assert result["qa"]["movement_lines"] == [{"page": 1, "rows": medir.WOD_ROWS}]
    print(f"\nWOD de 12 linhas: {[round(s, 2) for s in seconds]} s; pico: {_peak_mb()} MB")
    assert max(seconds) <= MAX_WOD_S


@pytest.mark.parametrize("size, a4", [
    ((841.89, 595.28), True), ((595.28, 841.89), True), ((842.0, 595.0), True),
    ((792.0, 612.0), False), ((841.89, 600.0), False),
])
def test_conferencia_de_a4(size, a4):
    assert medir.is_a4(size) is a4
