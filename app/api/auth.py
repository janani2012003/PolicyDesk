"""Sign in, sign out and 'who am I'."""

from pydantic import Field
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.api.deps import COOKIE, Input, current_user, ok, read_body, services
from app.domain import RateLimited, User
from app.security import authenticate, issue_token


class LoginInput(Input):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


def public(user: User) -> dict[str, object]:
    return {"email": user.email, "role": user.role, "departments": sorted(user.departments)}


async def login(request: Request) -> JSONResponse:
    app = services(request)
    address = request.client.host if request.client else "unknown"
    wait = app.login_limiter.check(address)
    if wait:
        raise RateLimited("Too many sign-in attempts.", wait)
    data = await read_body(request, LoginInput)
    # Password hashing is slow on purpose, so run it off the event loop.
    user = await run_in_threadpool(authenticate, app.db, data.email, data.password, app.clock())
    minutes = app.settings.session_minutes
    token = issue_token(user, app.settings.secret_key, app.clock(), minutes)
    response = ok({"user": public(user)})
    response.set_cookie(
        COOKIE,
        token,
        max_age=minutes * 60,
        httponly=True,  # page scripts cannot read it
        samesite="strict",  # other sites cannot send it
        secure=app.settings.is_prod,  # HTTPS only in production
    )
    return response


async def logout(request: Request) -> JSONResponse:
    response = ok({"signed_out": True})
    response.delete_cookie(COOKIE)
    return response


async def me(request: Request) -> JSONResponse:
    return ok({"user": public(await current_user(request))})


routes = [
    Route("/api/login", login, methods=["POST"]),
    Route("/api/logout", logout, methods=["POST"]),
    Route("/api/me", me),
]
