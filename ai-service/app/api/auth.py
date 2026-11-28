import hmac

from fastapi import HTTPException, Request

from app.config import Settings


def authorize(request: Request, settings: Settings) -> None:
    origin = request.headers.get("origin")
    if origin is not None and origin not in settings.cors_origins:
        raise HTTPException(403, detail={"code": "origin_denied"})
    if settings.service_token:
        provided = request.headers.get("x-service-token", "")
        if not hmac.compare_digest(provided.encode(), settings.service_token.encode()):
            raise HTTPException(401, detail={"code": "unauthorized"})
