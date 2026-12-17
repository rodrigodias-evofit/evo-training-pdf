import hashlib
import os

import weasyprint
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .auth import ReplayCache, SignatureError, verify
from .schemas import RenderKind

SECRET = os.environ.get("PDF_SHARED_SECRET", "").encode()
if len(SECRET) < 32:
    raise RuntimeError("PDF_SHARED_SECRET precisa de pelo menos 32 bytes")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
_cache = ReplayCache()
MAX_BODY = 1_000_000


@app.get("/healthz")
def healthz():
    return {"ok": True, "weasyprint": weasyprint.__version__}


async def _read_body(request: Request) -> tuple[bytes | None, str]:
    """Devolve o corpo e o SHA-256 dele. Acima de MAX_BODY o corpo é None: só o resumo é calculado."""
    digest = hashlib.sha256()
    body: bytearray | None = bytearray()
    async for chunk in request.stream():
        digest.update(chunk)
        if body is not None:
            body += chunk
            if len(body) > MAX_BODY:
                body = None
    return (None if body is None else bytes(body)), digest.hexdigest()


async def _guarded(request: Request, kind: RenderKind):
    body, body_sha256 = await _read_body(request)
    rid = request.headers.get("X-Evo-Request-Id", "")
    # A assinatura vem antes de qualquer outra checagem: quem não assina recebe sempre 401.
    try:
        verify(SECRET, request.headers.get("X-Evo-Timestamp"), request.headers.get("X-Evo-Signature"),
               body_sha256, rid, _cache)
    except SignatureError:
        return JSONResponse({"code": "SIGNATURE_INVALID"}, status_code=401)
    if body is None:
        return JSONResponse({"code": "PAYLOAD_TOO_LARGE"}, status_code=422)
    if not rid:
        return JSONResponse({"code": "REQUEST_ID_REQUIRED"}, status_code=422)
    return JSONResponse({"code": "NOT_IMPLEMENTED", "kind": kind}, status_code=501)


@app.post("/v1/render/week")
async def render_week(request: Request):
    return await _guarded(request, "week")


@app.post("/v1/render/wod")
async def render_wod(request: Request):
    return await _guarded(request, "wod")
