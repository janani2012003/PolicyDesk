"""Privacy rights for users, and the audit log for administrators."""

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app import repo
from app.api.deps import current_user, limit, ok, services
from app.retention import erase_user_data, export_user_data
from app.security import require_role


async def export(request: Request) -> JSONResponse:
    user = await current_user(request)
    limit(request, f"write:{user.id}")
    app = services(request)
    return ok(await run_in_threadpool(export_user_data, app.db, user))


async def erase(request: Request) -> JSONResponse:
    user = await current_user(request)
    limit(request, f"write:{user.id}")
    app = services(request)
    return ok(await run_in_threadpool(erase_user_data, app.db, user, app.clock()))


async def audit(request: Request) -> JSONResponse:
    user = await current_user(request)
    require_role(user, "admin")
    with services(request).db.session() as conn:
        rows = conn.execute(
            "SELECT seq, actor_id, action, detail, created_at FROM audit_log "
            "WHERE tenant_id = ? ORDER BY seq DESC LIMIT 100",
            (user.tenant_id,),
        )
        events = [dict(r) for r in rows]
        intact = repo.verify_audit_chain(conn)
    return ok({"chain_intact": intact, "events": events})


routes = [
    Route("/api/me/data", export, methods=["GET"]),
    Route("/api/me/data", erase, methods=["DELETE"]),
    Route("/api/admin/audit", audit),
]
