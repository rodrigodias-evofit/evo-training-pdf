import base64
import copy
import hashlib
import io
import json
import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from evo_pdf import main
from evo_pdf.auth import ReplayCache, sign_digest

EXAMPLES = Path(__file__).resolve().parents[1] / "contract" / "examples"
ROUTES = {"week": "/v1/render/week", "wod": "/v1/render/wod"}


def sign(secret: bytes, timestamp: int, body: bytes) -> str:
    """Espelho do cliente da API: assina o corpo inteiro. O serviço só confere (`evo_pdf.auth.verify`)."""
    return sign_digest(secret, timestamp, hashlib.sha256(body).hexdigest())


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


def example(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def post_week(client, payload: dict, request_id: str | None = None, route: str = "week"):
    body = json.dumps(payload).encode()
    return client.post(ROUTES[route], content=body, headers=signed_headers(body, request_id or payload["request_id"]))


def post_wod(client, payload: dict, request_id: str | None = None):
    return post_week(client, payload, request_id, "wod")


def with_days(days: list[dict], source: str = "week-ok") -> dict:
    """O exemplo com outros dias e com `expected` refeito."""
    payload = example(source)
    payload["days"] = copy.deepcopy(days)
    rows = [row for day in days for page in day["pages"] for block in page["blocks"] for row in block["rows"]]
    payload["expected"] = {"pages": 4 + sum(len(day["pages"]) for day in days),
                           "links": sum(1 for row in rows if row["video_query"])}
    return payload


def pdf_of(result: dict) -> bytes:
    return base64.b64decode(result["pdf_base64"])


def page_texts(pdf: bytes) -> list[str]:
    """Texto de cada página, com os espaços juntados: a quebra de linha depende da largura da coluna."""
    return [" ".join(page.extract_text().split()) for page in PdfReader(io.BytesIO(pdf)).pages]


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "_cache", ReplayCache())
    with TestClient(main.app) as c:
        yield c
