import hashlib
import logging
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

import weasyprint
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from . import render
from .auth import ReplayCache, SignatureError, verify
from .schemas import WeekPayload, WodPayload

logger = logging.getLogger("evo_pdf")

SECRET = os.environ.get("PDF_SHARED_SECRET", "").encode()
if len(SECRET) < 32:
    raise RuntimeError("PDF_SHARED_SECRET precisa de pelo menos 32 bytes")


@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # A versão do WeasyPrint vai para o log de partida (o mesmo do uvicorn), nunca para uma resposta HTTP.
    logging.getLogger("uvicorn.error").info("evo_pdf: weasyprint %s", weasyprint.__version__)
    yield


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=_lifespan)
_cache = ReplayCache()
MAX_BODY = 1_000_000


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    """Teste de vida. Não diz versão nem dependência: quem chama não precisa saber o que roda aqui."""
    return {"ok": True}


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


def _error(status: int, code: str, **headers: str) -> JSONResponse:
    """A resposta de erro leva só o código: nada do corpo recebido volta."""
    return JSONResponse({"code": code}, status_code=status, headers=headers)


async def _guarded(request: Request) -> tuple[bytes, str] | JSONResponse:
    """Devolve o corpo conferido e o identificador do pedido, ou a resposta de erro."""
    body, body_sha256 = await _read_body(request)
    rid = request.headers.get("X-Evo-Request-Id", "")
    # A assinatura vem antes de qualquer outra checagem: quem não assina recebe sempre 401.
    try:
        verify(SECRET, request.headers.get("X-Evo-Timestamp"), request.headers.get("X-Evo-Signature"),
               body_sha256, rid, _cache)
    except SignatureError:
        return _error(401, "SIGNATURE_INVALID")
    if body is None:
        return _error(422, "PAYLOAD_TOO_LARGE")
    if not rid:
        return _error(422, "REQUEST_ID_REQUIRED")
    return body, rid


async def _render(request: Request, model: type[WeekPayload] | type[WodPayload], run: Callable[..., Awaitable[dict]],
                  subject: str) -> JSONResponse:
    guarded = await _guarded(request)
    if isinstance(guarded, JSONResponse):
        return guarded
    body, rid = guarded
    try:
        payload = model.model_validate_json(body)
    except ValidationError:
        return _error(422, "INVALID_PAYLOAD")
    if payload.request_id != rid:
        return _error(422, "INVALID_PAYLOAD")
    try:
        return JSONResponse(await run(payload))
    except render.Busy:
        return _error(503, "BUSY", **{"Retry-After": "5"})
    except Exception as error:
        # Só o tipo: a mensagem do erro pode conter texto do corpo.
        logger.error("desenho %s falhou: %s", subject, type(error).__name__)
        return _error(500, "RENDER_FAILED")


@app.post("/v1/render/week")
async def render_week(request: Request) -> JSONResponse:
    return await _render(request, WeekPayload, render.run_week, "da semana")


@app.post("/v1/render/wod")
async def render_wod(request: Request) -> JSONResponse:
    return await _render(request, WodPayload, render.run_wod, "do WOD")
