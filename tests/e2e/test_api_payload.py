"""HIST-ET-020: o corpo real que a API mandou ao serviço (gravado pela pilha de ponta a ponta) é aceito e desenhado.

O arquivo chega em /payload/week-payload.json por um volume somente leitura, só no modo `scripts/verificar --e2e-payload`.
Sem o arquivo, o teste falha quando E2E_REQUIRE_PAYLOAD=1 e é pulado fora dela.
"""

import json
import os
from pathlib import Path

import pytest
from conftest import pdf_of, post_week

PAYLOAD = Path(os.environ.get("E2E_PAYLOAD_FILE", "/payload/week-payload.json"))


@pytest.fixture
def payload() -> dict:
    if not PAYLOAD.is_file():
        if os.environ.get("E2E_REQUIRE_PAYLOAD") == "1":
            pytest.fail(f"{PAYLOAD} ausente: rode a pilha da API e o teste de ciclo antes (E2E_REQUIRE_PAYLOAD=1)")
        pytest.skip("sem o corpo real da API (fora da pilha de ponta a ponta)")
    return json.loads(PAYLOAD.read_text(encoding="utf-8"))


def test_corpo_real_da_api_vira_pdf(client, payload):
    r = post_week(client, payload)
    assert r.status_code == 200, r.text[:300]
    result = r.json()
    qa = result["qa"]
    assert result["status"] == "ok", qa["problems"]
    assert qa["pages"] == payload["expected"]["pages"]
    assert qa["links"]["actual"] == qa["links"]["expected"]
    assert qa["links"]["expected"] == payload["expected"]["links"]
    assert qa["problems"] == []
    assert pdf_of(result).startswith(b"%PDF")
