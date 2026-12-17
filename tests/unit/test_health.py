import os
import subprocess
import sys

import pytest


def test_healthz(client):
    r = client.get("/healthz")
    assert (r.status_code, r.json()) == (200, {"ok": True, "weasyprint": "70.0"})


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_documentacao_fechada(client, path):
    assert client.get(path).status_code == 404


def start(secret: str | None) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k != "PDF_SHARED_SECRET"}
    if secret is not None:
        env["PDF_SHARED_SECRET"] = secret
    return subprocess.run([sys.executable, "-c", "import evo_pdf.main"], env=env, capture_output=True, text=True)


@pytest.mark.parametrize("secret", [None, "", "s" * 31])
def test_sem_segredo_de_32_bytes_nao_inicia(secret):
    result = start(secret)
    assert result.returncode != 0
    assert "PDF_SHARED_SECRET precisa de pelo menos 32 bytes" in result.stderr
    assert "s" * 31 not in result.stderr


def test_com_32_bytes_inicia():
    assert start("s" * 32).returncode == 0
