"""Critério 13 da HIST-ET-028: gerar a semana e o WOD não tenta rede.

`socket.connect` e os outros pontos de conexão falham e anotam a tentativa. A anotação pega também a tentativa cujo erro
alguma biblioteca engoliria. O contêiner já roda com `--network none`; este teste prova o mesmo no CI e fora dele.
"""
import importlib.util
import socket
from pathlib import Path

import pytest
from conftest import EXAMPLES, post_week, post_wod

_spec = importlib.util.spec_from_file_location("medir_pdf", Path(__file__).resolve().parents[1] / "scripts" / "medir_pdf.py")
medir = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(medir)


@pytest.fixture
def tentativas():
    with medir.NetworkTrap() as trap:
        yield trap.attempts


@pytest.mark.parametrize("tentar", [
    lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("192.0.2.1", 443)),
    lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect_ex(("192.0.2.1", 443)),
    lambda: socket.create_connection(("exemplo.test", 443), timeout=1),
    lambda: socket.getaddrinfo("exemplo.test", 443),
])
def test_a_armadilha_falha_e_anota(tentativas, tentar):
    with pytest.raises(ConnectionRefusedError):
        tentar()
    assert len(tentativas) == 1


def test_a_armadilha_anota_o_erro_engolido(tentativas):
    try:
        socket.create_connection(("exemplo.test", 443), timeout=1)
    except OSError:
        pass
    assert tentativas == ["create_connection ('exemplo.test', 443)"]


def test_a_armadilha_devolve_o_socket_original():
    original = socket.socket.connect
    with medir.NetworkTrap():
        assert socket.socket.connect is not original
    assert socket.socket.connect is original


def test_semana_sem_tentar_rede(client, tentativas):
    payload = medir.week_payload(EXAMPLES, "semana-sem-rede")
    result = post_week(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    # O PDF leva os links de vídeo, mas ninguém os abre: link no PDF não é conexão.
    assert result["qa"]["links"]["actual"] == payload["expected"]["links"] > 0
    assert tentativas == []


def test_wod_sem_tentar_rede(client, tentativas):
    payload = medir.wod_payload(EXAMPLES, "wod-sem-rede")
    result = post_wod(client, payload).json()
    assert result["status"] == "ok", result["qa"]["problems"]
    assert result["qa"]["links"]["actual"] == payload["expected"]["links"] > 0
    assert tentativas == []
