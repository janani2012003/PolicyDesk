
"""Application entry point and secure HTTP gateway."""

import importlib
import logging
import pkgutil
import secrets
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import BaseRoute, Mount
from starlette.staticfiles import StaticFiles

from app import api
from app.config import load_settings
from app.api.deps import COOKIE
from app.domain import AppError, RateLimited
from app.observability import request_id_var
from app.services import Services, build_services


logger = logging.getLogger("policydesk")
logger.setLevel(logging.INFO)

WEB = Path(__file__).resolve().parent.parent / "web" / "dist"

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; "
        "object-src 'none'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'self'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


def error_response(
    status: int,
    code: str,
    message: str,
) -> JSONResponse:
    """Create a safe, consistently structured error response."""
    return JSONResponse(
        {
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id_var.get(),
            }
        },
        status_code=status,
    )


async def handle_app_error(
    request: Request,
    error: AppError,
) -> JSONResponse:
    """Convert expected application errors into safe HTTP responses."""
    response = error_response(
        error.status,
        error.code,
        error.message,
    )

    if isinstance(error, RateLimited):
        response.headers["Retry-After"] = str(error.retry_after)

    return response


class Gateway(BaseHTTPMiddleware):
    """One security gateway around every HTTP request."""

    @staticmethod
    def refuse(
        request: Request,
        app_services: Services,
    ) -> Response | None:
        """Reject oversized bodies and unsafe cookie-based requests."""

        if request.method not in SAFE_METHODS:
            length = request.headers.get("content-length", "0")

            if (
                not length.isdigit()
                or int(length) > app_services.settings.max_body_bytes
            ):
                return error_response(
                    413,
                    "too_large",
                    "The request body is too large.",
                )

            if (
                request.cookies.get(COOKIE)
                and request.headers.get("x-requested-with") != "policydesk"
            ):
                return error_response(
                    403,
                    "csrf_check",
                    "The request failed the security check.",
                )

        return None

    async def dispatch(self, request: Request, call_next) -> Response:
        """Attach request identity, enforce security, and protect errors."""

        request_id = secrets.token_hex(8)
        context_token = request_id_var.set(request_id)

        try:
            refused = self.refuse(
                request,
                request.app.state.services,
            )

            if refused is not None:
                response = refused
            else:
                response = await call_next(request)

        except AppError as error:
            response = await handle_app_error(request, error)

        except Exception:
            logger.error("Unhandled application error")
            response = error_response(
                500,
                "internal_error",
                "An unexpected server error occurred.",
            )

        request.app.state.services.metrics.inc(
            "http_requests_total",
            route=request.url.path,
            status=str(response.status_code),
        )

        logger.info(
            "request",
            extra={
                "fields": {
                    "method": request.method,
                    "path": request.url.path,
                }
            },
        )

        response.headers["X-Request-ID"] = request_id

        for name, value in SECURITY_HEADERS.items():
            response.headers[name] = value

        request_id_var.reset(context_token)

        return response


def discover_routes() -> list[BaseRoute]:
    """Automatically collect routes from every app.api module."""

    discovered: list[BaseRoute] = []

    for module_info in pkgutil.iter_modules(api.__path__):
        if module_info.name.startswith("_"):
            continue

        module = importlib.import_module(
            f"app.api.{module_info.name}"
        )

        discovered.extend(getattr(module, "routes", []))

    return discovered


def create_app(services: Services | None = None) -> Starlette:
    """Create the application and its service dependencies."""

    if services is None:
        settings = load_settings()
        services = build_services(settings)

    routes = discover_routes()

    if WEB.is_dir():
        routes.append(
            Mount(
                "/",
                app=StaticFiles(
                    directory=str(WEB),
                    html=True,
                ),
                name="static",
            )
        )

    application = Starlette(
        routes=routes,
        exception_handlers={
            AppError: handle_app_error,
        },
    )

    application.state.services = services
    application.add_middleware(Gateway)

    return application


app = create_app()
