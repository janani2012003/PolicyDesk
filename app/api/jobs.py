"""Queue large documents instead of making the user wait."""

from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.api.ask import DocumentInput
from app.api.deps import current_user, limit, ok, read_body, services
from app.domain import NotFound
from app.jobs import JobQueue
from app.security import require_role


async def enqueue(request: Request) -> JSONResponse:
    user = await current_user(request)
    require_role(user, "admin")
    limit(request, f"write:{user.id}")
    data = await read_body(request, DocumentInput)
    app = services(request)
    job_id, new = JobQueue(app.db, app.clock).enqueue(
        user.tenant_id, "ingest", data.model_dump()
    )
    return ok({"job_id": job_id, "new": new}, 202)  # accepted, not finished yet


async def status(request: Request) -> JSONResponse:
    user = await current_user(request)
    require_role(user, "admin")
    with services(request).db.session() as conn:
        row = conn.execute(
            "SELECT id, status, attempts, last_error FROM jobs WHERE id = ? AND tenant_id = ?",
            (request.path_params["job_id"], user.tenant_id),
        ).fetchone()
    if row is None:
        raise NotFound("No such job.")
    return ok(dict(row))


routes = [
    Route("/api/admin/ingest-jobs", enqueue, methods=["POST"]),
    Route("/api/admin/jobs/{job_id:int}", status),
]
