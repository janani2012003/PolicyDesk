"""Helpers shared by the route modules."""

from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.domain import AuthError, Invalid, RateLimited, User
from app.security import user_from_token
from app.services import Services

COOKIE = "session"


class Input(BaseModel):
    """Base class for request bodies: unknown fields are an error."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def services(request: Request) -> Services:
    return request.app.state.services


async def current_user(request: Request) -> User:
    header = request.headers.get("authorization", "")
    token = header[7:] if header.startswith("Bearer ") else request.cookies.get(COOKIE, "")
    if not token:
        raise AuthError("Please sign in.")
    app = services(request)
    return await run_in_threadpool(user_from_token, app.db, token, app.settings.secret_key)


async def read_body[Model: BaseModel](request: Request, model: type[Model]) -> Model:
    raw = await request.body()
    if len(raw) > services(request).settings.max_body_bytes:
        raise Invalid("The request is too large.")
    try:
        return model.model_validate_json(raw)
    except ValidationError as error:
        first = error.errors()[0]
        field = ".".join(str(p) for p in first["loc"]) or "body"
        raise Invalid(f"{field}: {first['msg']}") from error


def limit(request: Request, key: str) -> None:
    wait = services(request).limiter.check(key)
    if wait:
        raise RateLimited("Too many requests. Please wait a moment.", wait)


def ok(data: Any, status: int = 200) -> JSONResponse:
    return JSONResponse(data, status_code=status)
