"""Build the web application: routes, security checks, errors and static files."""

import importlib
import pkgutil
import secrets
import time
from pathlib import Path

from dotenv import load_dotenv
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import BaseRoute, Mount, Route
from starlette.staticfiles import StaticFiles

import app.api
from app.config import load_settings
from app.domain import AppError, RateLimited
from app.observability import request_id_var, setup_logging
from app.services import Services, build_services

WEB = Path(__file__).resolve().parent.parent / "web" / "dist"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
log = setup_logging()


def error_response(status: int, code: str, message: str) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "request_id": request_id_var.get()}}
    return JSONResponse(body, status_code=status)


class Gateway(BaseHTTPMiddleware):
    """Runs around every request: id, size and CSRF checks, headers, metrics, log."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        app_services: Services = request.app.state.services
        request_id = secrets.token_hex(8)
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        try:
            response = self.refuse(request, app_services) or await call_next(request)
        except Exception as error:  # never send internal details to the browser
            log.error("unhandled", extra={"fields": {"error_type": type(error).__name__}})
            response = error_response(500, "server_error", "Something went wrong.")
        seconds = time.perf_counter() - started
        # Unknown paths share one label, so metrics cannot grow without limit.
        path = request.url.path
        route = path if path in request.app.state.paths else "other"
        app_services.metrics.inc(
            "http_requests_total", route=route, status=str(response.status_code)
        )
        app_services.metrics.observe(seconds)
        log.info(
            "request",
            extra={
                "fields": {
                    "method": request.method,
                    "route": route,
                    "status": response.status_code,
                    "ms": round(seconds * 1000, 1),
                }
            },
        )
        response.headers.update(SECURITY_HEADERS)
        response.headers["X-Request-ID"] = request_id
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if app_services.settings.is_prod:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        request_id_var.reset(token)
        return response

    @staticmethod
    def refuse(request: Request, app_services: Services) -> Response | None:
        if request.method in SAFE_METHODS:
            return None
        length = request.headers.get("content-length", "0")
        if not length.isdigit() or int(length) > app_services.settings.max_body_bytes:
            return error_response(413, "too_large", "The request is too large.")
        # CSRF: another website cannot add a custom header without our permission.
        uses_cookie = not request.headers.get("authorization")
        if uses_cookie and request.headers.get("x-requested-with") != "policydesk":
            return error_response(403, "csrf_check", "Missing X-Requested-With header.")
        return None


async def handle_app_error(request: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, AppError)
    response = error_response(error.status, error.code, error.message)
    if isinstance(error, RateLimited):
        response.headers["Retry-After"] = str(error.retry_after)
    return response


def discover_routes() -> list[BaseRoute]:
    found: list[BaseRoute] = []
    for module in sorted(pkgutil.iter_modules(app.api.__path__), key=lambda m: m.name):
        loaded = importlib.import_module(f"app.api.{module.name}")
        found += getattr(loaded, "routes", [])
    return found


def create_app(services: Services | None = None) -> Starlette:
    if services is None:
        load_dotenv()
        settings = load_settings()
        setup_logging()
        services = build_services(settings)
    routes = discover_routes()
    paths = {r.path for r in routes if isinstance(r, Route)}
    if WEB.is_dir():
        routes.append(Mount("/", app=StaticFiles(directory=WEB, html=True)))
        paths.add("/")
    application = Starlette(
        routes=routes,
        middleware=[Middleware(Gateway)],
        exception_handlers={AppError: handle_app_error},
    )
    application.state.services = services
    application.state.paths = paths
    return application
