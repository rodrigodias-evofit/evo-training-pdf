import hashlib
import time

import pytest
from conftest import ROUTES, signed_headers

from evo_pdf.auth import ReplayCache, SignatureError, sign, verify
from evo_pdf.main import MAX_BODY

SECRET = b"segredo-ficticio-de-teste-com-32-bytes"
NOW = 1_800_000_000
BODY = b'{"a":1}'
INVALID = {"code": "SIGNATURE_INVALID"}

# O que cada rota responde a um pedido bem assinado com um corpo fora do contrato. A do WOD ainda não existe.
PASSOU = {
    ROUTES["week"]: (422, {"code": "INVALID_PAYLOAD"}),
    ROUTES["wod"]: (501, {"code": "NOT_IMPLEMENTED", "kind": "wod"}),
}

rotas = pytest.mark.parametrize("path", ROUTES.values())


def check(ts=str(NOW), signature=None, body=BODY, rid="r1", cache=None, now=NOW):
    signature = sign(SECRET, NOW, BODY) if signature is None else signature
    verify(SECRET, ts, signature, hashlib.sha256(body).hexdigest(), rid, cache or ReplayCache(), now)


def test_vetor_fixo_da_formula():
    # Calculado fora do serviço: printf com o SHA-256 do corpo e `openssl dgst -sha256 -hmac`.
    assert sign(SECRET, NOW, BODY) == "v1=d5863f92d6ea09a1614193f6351c16630401ed11f729ea1a3eb9af0262dfa3cf"


def test_assinatura_valida_passa():
    check()


@pytest.mark.parametrize("desvio", [-60, 60])
def test_limite_da_janela_passa(desvio):
    check(now=NOW + desvio)


@pytest.mark.parametrize("desvio", [-61, 61])
def test_fora_da_janela_falha(desvio):
    with pytest.raises(SignatureError):
        check(now=NOW + desvio)


def test_corpo_adulterado_em_1_byte_falha():
    with pytest.raises(SignatureError):
        check(body=b'{"a":2}')


def test_segredo_diferente_falha():
    with pytest.raises(SignatureError):
        check(signature=sign(b"x" * 32, NOW, BODY))


def test_repeticao_falha_e_id_diferente_passa():
    cache = ReplayCache()
    check(cache=cache)
    with pytest.raises(SignatureError):
        check(cache=cache)
    check(cache=cache, rid="r2")


def test_repeticao_falha_ate_o_fim_da_janela():
    cache = ReplayCache()
    check(cache=cache, now=NOW - 60)
    with pytest.raises(SignatureError):
        check(cache=cache, now=NOW + 60)


def test_assinatura_invalida_nao_ocupa_o_registro_de_repetidos():
    cache = ReplayCache()
    with pytest.raises(SignatureError):
        check(cache=cache, signature="v1=00")
    check(cache=cache)


@pytest.mark.parametrize("ts", [None, "", "abc", "-1", "+1", "1_8", "1.5", "²", "9" * 13, "9" * 400, "9" * 5000])
def test_timestamp_ausente_ou_malformado_falha(ts):
    with pytest.raises(SignatureError):
        verify(SECRET, ts, sign(SECRET, NOW, BODY), hashlib.sha256(BODY).hexdigest(), "r1", ReplayCache(), NOW)


@pytest.mark.parametrize("signature", ["", "v1=", "ação", sign(SECRET, NOW, BODY)[3:], sign(SECRET, NOW, BODY) + "0"])
def test_assinatura_ausente_ou_malformada_falha(signature):
    with pytest.raises(SignatureError):
        check(signature=signature)


# Por HTTP


@rotas
def test_http_valida_passa_pela_assinatura(client, path):
    r = client.post(path, content=BODY, headers=signed_headers(BODY))
    assert (r.status_code, r.json()) == PASSOU[path]


@rotas
def test_http_sem_assinatura_401(client, path):
    r = client.post(path, content=BODY, headers={"X-Evo-Request-Id": "r1"})
    assert (r.status_code, r.json()) == (401, INVALID)


@rotas
@pytest.mark.parametrize("nome", ["X-Evo-Timestamp", "X-Evo-Signature"])
def test_http_falta_um_cabecalho_401(client, path, nome):
    headers = signed_headers(BODY)
    del headers[nome]
    assert client.post(path, content=BODY, headers=headers).status_code == 401


@rotas
def test_http_vencida_401(client, path):
    headers = signed_headers(BODY, ts=int(time.time()) - 62)
    assert client.post(path, content=BODY, headers=headers).status_code == 401


@rotas
def test_http_corpo_adulterado_401(client, path):
    assert client.post(path, content=b'{"a":2}', headers=signed_headers(BODY)).status_code == 401


@rotas
def test_http_repetida_401(client, path):
    headers = signed_headers(BODY)
    assert client.post(path, content=BODY, headers=headers).status_code == PASSOU[path][0]
    r = client.post(path, content=BODY, headers=headers)
    assert (r.status_code, r.json()) == (401, INVALID)


@rotas
def test_http_sem_request_id_422(client, path):
    r = client.post(path, content=BODY, headers=signed_headers(BODY, request_id=None))
    assert (r.status_code, r.json()) == (422, {"code": "REQUEST_ID_REQUIRED"})


@rotas
def test_http_dois_ids_no_mesmo_segundo_passam(client, path):
    ts = int(time.time())
    for rid in ("r1", "r2"):
        assert client.post(path, content=BODY, headers=signed_headers(BODY, rid, ts)).status_code == PASSOU[path][0]


@rotas
def test_http_limite_de_1_mb(client, path):
    limite = b"x" * MAX_BODY
    r = client.post(path, content=limite, headers=signed_headers(limite, "r1"))
    assert (r.status_code, r.json()) == PASSOU[path]
    acima = limite + b"x"
    r = client.post(path, content=acima, headers=signed_headers(acima, "r2"))
    assert (r.status_code, r.json()) == (422, {"code": "PAYLOAD_TOO_LARGE"})


@rotas
def test_http_sem_assinatura_valida_recebe_401_antes_de_qualquer_outra_checagem(client, path):
    grande = b"x" * (2 * MAX_BODY)
    assert client.post(path, content=grande).status_code == 401
    adulterado = client.post(path, content=grande + b"x", headers=signed_headers(grande))
    assert (adulterado.status_code, adulterado.json()) == (401, INVALID)
    assert client.post(path, content=BODY).status_code == 401  # também sem X-Evo-Request-Id
    assert client.post(path, content=b"").status_code == 401


@rotas
@pytest.mark.parametrize("nome, valor", [
    ("X-Evo-Signature", "v1=ação".encode("latin-1")),
    ("X-Evo-Signature", b"\xff\xfe"),
    ("X-Evo-Timestamp", b"9" * 400),
    ("X-Evo-Timestamp", b"\xb2"),
])
def test_http_cabecalho_estranho_da_401_e_nao_500(client, path, nome, valor):
    headers = {**signed_headers(BODY), nome: valor}
    assert client.post(path, content=BODY, headers=headers).status_code == 401
