from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import router
from app.config import Settings
from app.container import build_chat_service
from app.services.sessions import ClientRateLimit, SessionStore


def create_app(settings: Settings | None = None, *,
               groq_transport: httpx.AsyncBaseTransport | None = None,
               catalog_transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.settings = settings
        if not settings.chat_enabled:
            yield
            return
        app.state.client_limits = ClientRateLimit(settings.client_rpm)
        app.state.sessions = SessionStore(settings.session_ttl_s, settings.session_capacity, settings.max_concurrency)
        async with (
            httpx.AsyncClient(base_url=settings.groq_base_url + "/", timeout=settings.timeout_s,
                              transport=groq_transport, trust_env=False) as groq_http,
            httpx.AsyncClient(base_url=settings.catalog_base_url, timeout=settings.catalog_timeout_s,
                              transport=catalog_transport, trust_env=False) as catalog_http,
        ):
            app.state.chat_service = build_chat_service(settings, groq_http, catalog_http)
            yield

    app = FastAPI(title="XOÀI AI Chat", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["POST"],
                       allow_headers=["Content-Type"], max_age=600)
    app.include_router(router)
    return app
