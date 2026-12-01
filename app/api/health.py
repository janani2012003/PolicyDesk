"""Health checks used by the hosting platform and monitors."""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app import __version__
from app.api.deps import ok, services


async def alive(request: Request) -> JSONResponse:
    """Liveness: is the process running? Checks nothing else."""
    return ok({"status": "ok", "version": __version__})


def ready(request: Request) -> JSONResponse:
    """Readiness: can this server do useful work right now?"""
    try:
        with services(request).db.session() as conn:
            documents = conn.execute("SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
    except Exception:
        return ok({"status": "database unavailable"}, 503)
    return ok({"status": "ready", "documents": documents})


routes = [Route("/healthz", alive), Route("/readyz", ready)]
