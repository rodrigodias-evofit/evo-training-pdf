"""O corpo do pedido não vai para o registro nem para o disco. O teste usa o serviço real, em outro processo."""
import http.client
import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

from conftest import ROUTES, example, signed_headers

PASTAS = ["/tmp", "/var/tmp", "/dev/shm", "/app", str(Path.home())]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(port: int, path: str, body: bytes, headers: dict[str, str]) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        conn.request("POST", path, body=body, headers=headers)
        r = conn.getresponse()
        return r.status, r.read()
    finally:
        conn.close()


def wait_up(port: int, process: subprocess.Popen) -> None:
    for _ in range(150):
        assert process.poll() is None, "o serviço não iniciou"
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            return
        except OSError:
            time.sleep(0.2)
    raise AssertionError("o serviço não abriu a porta")


def files_with(text: bytes, since: float) -> list[str]:
    found = []
    for pasta in PASTAS:
        for folder, _, names in os.walk(pasta):
            for name in names:
                path = Path(folder) / name
                try:
                    if path.is_file() and path.stat().st_mtime >= since and text in path.read_bytes():
                        found.append(str(path))
                except OSError:
                    continue
    return found


def test_corpo_nao_aparece_no_registro_nem_no_disco():
    # A frase é sorteada: o próprio arquivo de teste não pode contê-la.
    frase = f"sentinela-{secrets.token_hex(12)}".encode()
    since = time.time() - 1
    port = free_port()
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "evo_pdf.main:app", "--host", "127.0.0.1", "--port", str(port),
         "--log-level", "trace"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        wait_up(port, process)
        curto = b'{"texto":"' + frase + b'"}'
        grande = frase + b"x" * 1_000_000
        agora = int(time.time())
        for i, path in enumerate(ROUTES.values()):
            casos = [
                (422, curto, signed_headers(curto, f"{path}-1")),
                (422, curto, signed_headers(curto, None, agora - i)),
                (422, grande, signed_headers(grande, f"{path}-2")),
                (401, curto, {}),
                (401, grande, {}),
                (401, curto, {**signed_headers(curto), "X-Evo-Signature": "v1=00"}),
            ]
            for status, body, headers in casos:
                got, answer = post(port, path, body, headers)
                assert got == status
                assert frase not in answer
        semana = example("week-ok")
        semana["cover"]["athlete_name"] = frase.decode()
        for pages, rid in ((7, "semana-ok"), (6, "semana-reprovada")):
            semana["expected"]["pages"], semana["request_id"] = pages, rid
            body = json.dumps(semana).encode()
            status, answer = post(port, ROUTES["week"], body, signed_headers(body, rid))
            assert status == 200 and (b'"status":"ok"' in answer) == (pages == 7)
            assert frase not in answer
        wod = example("wod")
        wod["wod"]["title"] = frase.decode()
        for expected, rid in ((2, "wod-ok"), (3, "wod-reprovado")):
            wod["expected"]["links"], wod["request_id"] = expected, rid
            body = json.dumps(wod).encode()
            status, answer = post(port, ROUTES["wod"], body, signed_headers(body, rid))
            assert status == 200 and (b'"status":"ok"' in answer) == (expected == 2)
            assert frase not in answer
        no_disco = files_with(frase, since)
    finally:
        process.terminate()
        output, _ = process.communicate(timeout=20)
    assert b"POST /v1/render/week" in output  # prova que a saída foi capturada
    assert b"evo_pdf: weasyprint 70.0" in output  # a versão fica no log de partida, não no /healthz
    assert frase not in output
    assert no_disco == []
