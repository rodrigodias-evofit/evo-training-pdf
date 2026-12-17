import hashlib
import os
import time

import pytest
from fastapi.testclient import TestClient

from evo_pdf import main
from evo_pdf.auth import ReplayCache, sign_digest

ROUTES = {"week": "/v1/render/week", "wod": "/v1/render/wod"}


def signed_headers(body: bytes, request_id: str | None = "pedido-1", ts: int | None = None) -> dict[str, str]:
    """Assina com o segredo do ambiente de teste, como a API faz."""
    ts = int(time.time()) if ts is None else ts
    secret = os.environ["PDF_SHARED_SECRET"].encode()
    headers = {
        "X-Evo-Timestamp": str(ts),
        "X-Evo-Signature": sign_digest(secret, ts, hashlib.sha256(body).hexdigest()),
    }
    if request_id is not None:
        headers["X-Evo-Request-Id"] = request_id
    return headers


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "_cache", ReplayCache())
    with TestClient(main.app) as c:
        yield c
