import httpx
from aicore.llm.groq_client import GroqClient

from app.clients.xoai_api import XoaiCatalog
from app.config import Settings
from app.services.chat_service import ChatService


def build_chat_service(settings: Settings, groq_http: httpx.AsyncClient,
                       catalog_http: httpx.AsyncClient) -> ChatService:
    return ChatService(GroqClient(groq_http, settings.groq_api_key),
                       XoaiCatalog(catalog_http), settings.timeout_s)
