"""TP-6: 10 páginas em até 30 s, no contêiner de 768 MB sem rede. Rode com `-s` para ver a medida."""
import copy
import time
from pathlib import Path

import pytest
from conftest import example, post_week, with_days

PEAK = Path("/sys/fs/cgroup/memory.peak")
MAX_SECONDS, MAX_MB = 30, 700


def ten_pages() -> dict:
    """Capa, índice, 6 dias com 13 linhas, referência e acompanhamento."""
    full = example("week-full")
    days = [copy.deepcopy(full["days"][1]) for _ in range(6)]
    return with_days(days, "week-full")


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
            peaks.append(int(PEAK.read_text()) / 2**20)
    print(f"\n10 páginas: {[round(s, 2) for s in seconds]} s; pico de memória: {[round(p) for p in peaks]} MB")
    assert max(seconds) < MAX_SECONDS
    if not peaks:
        pytest.skip("sem memory.peak: só o tempo foi medido")
    assert max(peaks) < MAX_MB
