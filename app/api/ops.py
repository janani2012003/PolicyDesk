"""Monitoring: Prometheus metrics and an operations summary."""

import hmac

from starlette.requests import Request
from starlette.responses import JSONResponse, PlainTextResponse, Response
from starlette.routing import Route

from app import repo
from app.api.deps import current_user, ok, services
from app.cost import month_start, tokens_this_month
from app.evaluation import percentile
from app.security import require_role


def metrics(request: Request) -> Response:
    """For the monitoring system only. Switched off unless METRICS_TOKEN is set."""
    app = services(request)
    token = app.settings.metrics_token
    given = request.headers.get("authorization", "")
    if not token or not hmac.compare_digest(given.encode(), f"Bearer {token}".encode()):
        return PlainTextResponse("not found", status_code=404)
    return PlainTextResponse(app.metrics.render())


async def summary(request: Request) -> JSONResponse:
    user = await current_user(request)
    require_role(user, "admin")
    app = services(request)
    now, tenant = app.clock(), user.tenant_id
    with app.db.session() as conn:
        day = conn.execute(
            "SELECT status, latency_ms FROM interactions "
            "WHERE tenant_id = ? AND created_at >= ? AND status != 'agent'",
            (tenant, now - 86_400),
        ).fetchall()
        cost = conn.execute(
            "SELECT COALESCE(SUM(cost_usd), 0) AS c FROM interactions "
            "WHERE tenant_id = ? AND created_at >= ?",
            (tenant, month_start(now)),
        ).fetchone()["c"]
        votes = conn.execute(
            "SELECT COALESCE(SUM(f.rating = 1), 0) AS up, "
            "COALESCE(SUM(f.rating = -1), 0) AS down FROM feedback f "
            "JOIN interactions i ON i.id = f.interaction_id WHERE i.tenant_id = ?",
            (tenant,),
        ).fetchone()
        queued = conn.execute(
            "SELECT status, COUNT(*) AS n FROM jobs WHERE tenant_id = ? GROUP BY status",
            (tenant,),
        ).fetchall()
        used = tokens_this_month(conn, tenant, now)
        intact = repo.verify_audit_chain(conn)
    statuses: dict[str, int] = {}
    for row in day:
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    breaker = getattr(app.model, "breaker", None)
    return ok(
        {
            "answers_24h": statuses,
            "p95_latency_ms_24h": round(percentile([r["latency_ms"] for r in day], 95), 1),
            "tokens_month": used,
            "token_budget": app.settings.monthly_token_budget,
            "cost_usd_month": round(cost, 6),
            "feedback": {"up": votes["up"], "down": votes["down"]},
            "jobs": {r["status"]: r["n"] for r in queued},
            "model": app.model.name,
            "circuit": breaker.state if breaker else "not used",
            "audit_chain_intact": intact,
        }
    )


routes = [Route("/metrics", metrics), Route("/api/admin/ops", summary)]
