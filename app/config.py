"""Settings come from environment variables (12-factor app, factor III)."""

import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass

DEV_ONLY_SECRET = "dev-only-secret-change-me-before-production"


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    secret_key: str = DEV_ONLY_SECRET
    database_path: str = "var/policydesk.db"
    llm_provider: str = "offline"  # offline | gemini | openai
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_api_url: str = ""
    embedding_provider: str = "offline"  # offline | gemini
    embedding_model: str = "gemini-embedding-2"
    price_input_per_million: float = 0.30
    price_output_per_million: float = 2.50
    monthly_token_budget: int = 2_000_000
    rate_limit_per_minute: int = 30
    login_limit_per_minute: int = 10
    session_minutes: int = 30
    max_question_chars: int = 500
    max_body_bytes: int = 64_000
    cache_ttl_seconds: int = 300
    metrics_token: str = ""
    offline_delay_ms: int = 0

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Read settings, and refuse to start with unsafe production values."""
    source = os.environ if env is None else env
    defaults = Settings()

    def text(name: str, default: str) -> str:
        return source.get(name, "").strip() or default

    def number(name: str, default: int) -> int:
        return int(text(name, str(default)))

    app_env = text("APP_ENV", defaults.env)
    secret = source.get("SECRET_KEY", "").strip()
    if app_env == "prod" and (len(secret) < 32 or secret == DEV_ONLY_SECRET):
        raise RuntimeError("SECRET_KEY must be a random value of 32+ characters")
    if not secret:
        # A fresh random key in development: sessions end when the app restarts.
        secret = secrets.token_urlsafe(48)

    settings = Settings(
        env=app_env,
        secret_key=secret,
        database_path=text("DATABASE_PATH", defaults.database_path),
        llm_provider=text("LLM_PROVIDER", defaults.llm_provider),
        llm_api_key=text("LLM_API_KEY", ""),
        llm_model=text("LLM_MODEL", defaults.llm_model),
        llm_api_url=text("LLM_API_URL", ""),
        embedding_provider=text("EMBEDDING_PROVIDER", defaults.embedding_provider),
        embedding_model=text("EMBEDDING_MODEL", defaults.embedding_model),
        price_input_per_million=float(
            text("PRICE_INPUT_PER_MILLION", str(defaults.price_input_per_million))
        ),
        price_output_per_million=float(
            text("PRICE_OUTPUT_PER_MILLION", str(defaults.price_output_per_million))
        ),
        monthly_token_budget=number("MONTHLY_TOKEN_BUDGET", defaults.monthly_token_budget),
        rate_limit_per_minute=number("RATE_LIMIT_PER_MINUTE", defaults.rate_limit_per_minute),
        login_limit_per_minute=number(
            "LOGIN_LIMIT_PER_MINUTE", defaults.login_limit_per_minute
        ),
        session_minutes=number("SESSION_MINUTES", defaults.session_minutes),
        cache_ttl_seconds=number("CACHE_TTL_SECONDS", defaults.cache_ttl_seconds),
        metrics_token=text("METRICS_TOKEN", ""),
        offline_delay_ms=number("OFFLINE_DELAY_MS", 0),
    )
    if settings.llm_provider != "offline" and not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is needed when LLM_PROVIDER is not 'offline'")
    if settings.llm_provider == "openai" and not settings.llm_api_url:
        raise RuntimeError("LLM_API_URL is needed when LLM_PROVIDER is 'openai'")
    return settings
