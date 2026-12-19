import math
import os
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from aicore.llm.groq_client import BASE_URL, MODEL


def url(value: str, name: str, *, origin: bool = False) -> str:
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise ValueError(f"Invalid {name}") from None
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment or (origin and parsed.path)
            or port == 0
            or any(character.isspace() for character in value)):
        raise ValueError(f"Invalid {name}")
    return value


DEFAULT_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


@dataclass(frozen=True)
class Settings:
    chat_enabled: bool = False
    groq_api_key: str = field(default="", repr=False)
    groq_model: str = MODEL
    groq_base_url: str = BASE_URL
    catalog_base_url: str = "http://localhost:8080"
    service_token: str = field(default="", repr=False)
    cors_origins: tuple[str, ...] = DEFAULT_ORIGINS
    timeout_s: float = 30
    catalog_timeout_s: float = 4
    session_ttl_s: int = 1800
    session_capacity: int = 2000
    client_rpm: int = 12
    max_concurrency: int = 3

    def __post_init__(self) -> None:
        if self.groq_model != MODEL or self.groq_base_url != BASE_URL:
            raise ValueError("GROQ_MODEL and GROQ_BASE_URL must identify the configured Groq model")
        if self.chat_enabled and (not self.groq_api_key or not self.groq_api_key.isascii()
                                  or not self.groq_api_key.isprintable() or any(c.isspace() for c in self.groq_api_key)):
            raise ValueError("GROQ_API_KEY is required when AI_CHAT_ENABLED=true")
        if self.service_token and (len(self.service_token) < 32 or not self.service_token.isascii()
                                   or not self.service_token.isprintable() or any(c.isspace() for c in self.service_token)):
            raise ValueError("AI_SERVICE_TOKEN must have at least 32 printable non-space ASCII characters")
        url(self.catalog_base_url, "XOAI_API_BASE_URL", origin=True)
        for origin in self.cors_origins:
            url(origin, "AI_CORS_ORIGINS", origin=True)
        if (not math.isfinite(self.timeout_s) or not 0 < self.timeout_s <= 55
                or not math.isfinite(self.catalog_timeout_s) or not 0 < self.catalog_timeout_s <= 20
                or not 1 <= self.session_ttl_s <= 86400 or not 1 <= self.session_capacity <= 10000
                or not 1 <= self.client_rpm <= 120 or not 1 <= self.max_concurrency <= 20):
            raise ValueError("Invalid AI timeout, session, rate or concurrency settings")

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ
        enabled = env.get("AI_CHAT_ENABLED", "false").lower()
        if enabled not in {"true", "false"}:
            raise ValueError("AI_CHAT_ENABLED must be true or false")
        try:
            limits = {
                "timeout_s": float(env.get("AI_CHAT_TIMEOUT_S", cls.timeout_s)),
                "catalog_timeout_s": float(env.get("AI_CATALOG_TIMEOUT_S", cls.catalog_timeout_s)),
                "session_ttl_s": int(env.get("AI_SESSION_TTL_S", cls.session_ttl_s)),
                "session_capacity": int(env.get("AI_SESSION_CAPACITY", cls.session_capacity)),
                "client_rpm": int(env.get("AI_CLIENT_RPM", cls.client_rpm)),
                "max_concurrency": int(env.get("AI_MAX_CONCURRENCY", cls.max_concurrency)),
            }
        except ValueError:
            raise ValueError("Invalid numeric AI setting") from None
        settings = cls(
            chat_enabled=enabled == "true", groq_api_key=env.get("GROQ_API_KEY", ""),
            groq_model=env.get("GROQ_MODEL", MODEL), groq_base_url=env.get("GROQ_BASE_URL", BASE_URL).rstrip("/"),
            catalog_base_url=env.get("XOAI_API_BASE_URL", cls.catalog_base_url).rstrip("/"),
            service_token=env.get("AI_SERVICE_TOKEN", ""),
            cors_origins=tuple(origin.strip().rstrip("/") for origin in
                               env.get("AI_CORS_ORIGINS", ",".join(DEFAULT_ORIGINS)).split(",") if origin.strip()),
            **limits,
        )
        if settings.chat_enabled and not settings.service_token:
            raise ValueError("AI_SERVICE_TOKEN is required when AI_CHAT_ENABLED=true")
        return settings
