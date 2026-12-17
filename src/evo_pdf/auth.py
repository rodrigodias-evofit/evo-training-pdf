"""Assinatura entre a API e o serviço (D-17).

A assinatura é HMAC-SHA-256 de `timestamp + "." + SHA-256(corpo)`, no formato `v1=<hex>`.
"""
import hashlib
import hmac
import re
import time

MAX_SKEW_SEC = 60
# Só dígitos ASCII e tamanho limitado: um número enorme faria a conta com `now` estourar e virar erro 500.
_TIMESTAMP = re.compile(r"[0-9]{1,12}")


class SignatureError(Exception):
    """Assinatura ausente, inválida, vencida ou repetida."""


class ReplayCache:
    def __init__(self) -> None:
        self._seen: dict[tuple[str, int], float] = {}

    def check_and_add(self, request_id: str, ts: int, now: float) -> bool:
        self._seen = {k: v for k, v in self._seen.items() if now - v <= 2 * MAX_SKEW_SEC}
        key = (request_id, ts)
        if key in self._seen:
            return False
        self._seen[key] = now
        return True


def sign_digest(secret: bytes, timestamp: int, body_sha256: str) -> str:
    mac = hmac.new(secret, f"{timestamp}.{body_sha256}".encode(), hashlib.sha256).hexdigest()
    return f"v1={mac}"


def sign(secret: bytes, timestamp: int, body: bytes) -> str:
    return sign_digest(secret, timestamp, hashlib.sha256(body).hexdigest())


def verify(secret: bytes, timestamp_header: str | None, signature_header: str | None,
           body_sha256: str, request_id: str, cache: ReplayCache, now: float | None = None) -> None:
    """Recebe o SHA-256 do corpo, e não o corpo, para o serviço conferir corpo grande sem guardá-lo na memória."""
    now = time.time() if now is None else now
    if not _TIMESTAMP.fullmatch(timestamp_header or ""):
        raise SignatureError("timestamp ausente ou inválido")
    ts = int(timestamp_header)
    if abs(now - ts) > MAX_SKEW_SEC:
        raise SignatureError("timestamp fora da janela")
    expected = sign_digest(secret, ts, body_sha256)
    # A comparação usa bytes: `compare_digest` levanta TypeError quando recebe texto com acento.
    if not hmac.compare_digest((signature_header or "").encode(), expected.encode()):
        raise SignatureError("assinatura inválida")
    if not cache.check_and_add(request_id, ts, now):
        raise SignatureError("pedido repetido")
