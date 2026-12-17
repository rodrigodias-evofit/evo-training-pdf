import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from conftest import example, post_week

from evo_pdf import render


def numbered(i: int) -> dict:
    return {**example("week-ok"), "request_id": f"pedido-{i}"}


def free_slots() -> int:
    return render._slots._value


def wait_for(condition) -> None:
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline, "a fila não chegou ao estado esperado"
        time.sleep(0.01)


def test_o_sexto_pedido_recebe_503(client, monkeypatch):
    release, running = threading.Event(), []

    def wait(payload):
        running.append(payload.request_id)
        assert release.wait(20)
        return {"status": "ok"}

    monkeypatch.setattr(render, "render_week", wait)
    with ThreadPoolExecutor(5) as pool:
        try:
            accepted = [pool.submit(post_week, client, numbered(i)) for i in range(5)]
            wait_for(lambda: free_slots() == 0 and running)
            assert len(running) == 1  # um em execução, quatro esperando
            refused = post_week(client, numbered(6))
        finally:
            release.set()
        assert (refused.status_code, refused.json()) == (503, {"code": "BUSY"})
        assert refused.headers["Retry-After"] == "5"
        assert [f.result().status_code for f in accepted] == [200] * 5
    wait_for(lambda: free_slots() == 5)
    assert post_week(client, numbered(7)).status_code == 200


def test_erro_no_desenho_vira_500_sem_texto_e_devolve_a_vaga(client, monkeypatch, caplog):
    def fail(payload):
        raise ValueError(f"falhou com {payload.cover.athlete_name}")

    monkeypatch.setattr(render, "render_week", fail)
    with caplog.at_level(logging.DEBUG):
        for i in range(6):
            r = post_week(client, numbered(i))
            assert (r.status_code, r.json()) == (500, {"code": "RENDER_FAILED"})
            wait_for(lambda: free_slots() == 5)
    assert "ValueError" in caplog.text
    assert "Aluno Exemplo" not in caplog.text
