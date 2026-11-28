import asyncio
import logging
import math

from aicore.errors import ProviderError, ProviderRateLimit, ProviderTimeout, ToolError
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import ValidationError
from starlette.requests import ClientDisconnect

from app.api.auth import authorize
from app.clients.xoai_api import CatalogError, CatalogTimeout
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.sessions import ChatBusy, SessionBusy, SessionExpired

router = APIRouter()
logger = logging.getLogger(__name__)
MAX_BODY = 16 * 1024


def failure(status: int, code: str, *, retry_after: int | None = None) -> HTTPException:
    return HTTPException(status, detail={"code": code},
                         headers={"Retry-After": str(retry_after)} if retry_after else None)


async def parse_request(request: Request) -> ChatRequest:
    if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
        raise failure(415, "json_required")
    raw = bytearray()
    try:
        async for chunk in request.stream():
            if len(raw) + len(chunk) > MAX_BODY:
                raise failure(413, "body_too_large")
            raw.extend(chunk)
        return ChatRequest.model_validate_json(raw)
    except (ValidationError, ClientDisconnect):
        raise failure(422, "invalid_request") from None


@router.get("/health")
async def health(request: Request) -> dict:
    return {"status": "ok", "chat_enabled": request.app.state.settings.chat_enabled}


@router.post("/ai/chat", response_model=ChatResponse)
async def chat(request: Request, response: Response) -> ChatResponse:
    app = request.app.state
    settings = app.settings
    if not settings.chat_enabled:
        raise failure(503, "chat_disabled")
    authorize(request, settings)
    client = request.client.host if request.client else "unknown"
    if not app.client_limits.consume(client):
        raise failure(429, "client_rate_limited", retry_after=60)
    try:
        async with asyncio.timeout(settings.timeout_s):
            body = await parse_request(request)
            with app.sessions.open(body.session_id) as (session_id, state):
                result, updated_state = await app.chat_service.reply(body.message, state)
                app.sessions.save(session_id, updated_state)
    except SessionExpired:
        raise failure(410, "session_expired") from None
    except SessionBusy:
        raise failure(409, "session_busy") from None
    except ChatBusy:
        raise failure(429, "service_busy", retry_after=2) from None
    except ProviderRateLimit as error:
        raise failure(429, "provider_rate_limited", retry_after=math.ceil(error.retry_after)) from None
    except CatalogTimeout:
        raise failure(504, "catalog_timeout") from None
    except (ProviderTimeout, TimeoutError):
        raise failure(504, "chat_timeout") from None
    except CatalogError:
        logger.warning("Catalog request failed")
        raise failure(502, "catalog_unavailable") from None
    except (ProviderError, ToolError) as error:
        logger.warning("Chat resolution failed type=%s", type(error).__name__)
        raise failure(502, "provider_unavailable") from None
    response.headers["Cache-Control"] = "no-store"
    return ChatResponse(session_id=session_id, **result.model_dump())
