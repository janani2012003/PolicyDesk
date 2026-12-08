
"""Application configuration loaded from environment variables."""

import os
import secrets
from dataclasses import dataclass
from typing import Mapping


DEV_ONLY_SECRET = "dev-only-secret-change-me-before-production"


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    secret_key: str = DEV_ONLY_SECRET
    database_path: str = "var/policydesk.db"

    llm_provider: str = "offline"
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_api_url: str = ""

    embedding_provider: str = "offline"
    embedding_model: str = "gemini-embedding-2"

    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5
    monthly_token_budget: int = 2000000

    rate_limit_per_minute: int = 30
    login_limit_per_minute: int = 10
    session_minutes: int = 30

    max_question_chars: int = 500
    max_body_bytes: int = 64000
    cache_ttl_seconds: int = 300

    metrics_token: str = ""
    offline_delay_ms: int = 0

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    source = os.environ if env is None else env

    app_env = source.get("APP_ENV", "dev").strip().lower()
    secret_key = source.get("SECRET_KEY", "")

    if not secret_key and app_env != "prod":
        secret_key = secrets.token_urlsafe(32)

    if app_env == "prod":
        if len(secret_key) < 32 or secret_key == DEV_ONLY_SECRET:
            raise RuntimeError("Production requires a strong SECRET_KEY")

    llm_provider = source.get("LLM_PROVIDER", "offline").strip().lower()
    llm_api_key = source.get("LLM_API_KEY", "").strip()

    if llm_provider != "offline" and not llm_api_key:
        raise RuntimeError("LLM_API_KEY is required for the selected provider")

    return Settings(
        env=app_env,
        secret_key=secret_key,
        database_path=source.get("DATABASE_PATH", "var/policydesk.db"),
        llm_provider=llm_provider,
        llm_api_key=llm_api_key,
        llm_model=source.get("LLM_MODEL", "gemini-3.5-flash-lite"),
        llm_api_url=source.get("LLM_API_URL", ""),
        embedding_provider=source.get("EMBEDDING_PROVIDER", "offline").strip().lower(),
        embedding_model=source.get("EMBEDDING_MODEL", "gemini-embedding-2"),
        price_input_per_million=float(source.get("PRICE_INPUT_PER_MILLION", "0.3")),
        price_output_per_million=float(source.get("PRICE_OUTPUT_PER_MILLION", "2.5")),
        monthly_token_budget=int(source.get("MONTHLY_TOKEN_BUDGET", "2000000")),
        rate_limit_per_minute=int(source.get("RATE_LIMIT_PER_MINUTE", "30")),
        login_limit_per_minute=int(source.get("LOGIN_LIMIT_PER_MINUTE", "10")),
        session_minutes=int(source.get("SESSION_MINUTES", "30")),
        max_question_chars=int(source.get("MAX_QUESTION_CHARS", "500")),
        max_body_bytes=int(source.get("MAX_BODY_BYTES", "64000")),
        cache_ttl_seconds=int(source.get("CACHE_TTL_SECONDS", "300")),
        metrics_token=source.get("METRICS_TOKEN", ""),
        offline_delay_ms=int(source.get("OFFLINE_DELAY_MS", "0")),
    )
