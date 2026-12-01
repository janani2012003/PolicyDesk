"""Agent requests, approvals and tickets."""

from dataclasses import asdict

from pydantic import Field
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.agent import AgentService
from app.api.deps import Input, current_user, limit, ok, read_body, services
from app.ml.triage import load_triage
from app.tickets import TicketService


class AgentInput(Input):
    request: str = Field(max_length=2000)


class ConfirmInput(Input):
    token: str = Field(min_length=8, max_length=80)


class TicketInput(Input):
    title: str = Field(max_length=200)
    body: str = Field(max_length=2000)


def ticket_service(request: Request) -> TicketService:
    app = services(request)
    triage = load_triage()
    return TicketService(app.db, app.clock, triage.predict if triage else None)


def agent_service(request: Request) -> AgentService:
    app = services(request)
    return AgentService(app.rag, ticket_service(request), app.clock)


async def run_agent(request: Request) -> JSONResponse:
    user = await current_user(request)
    limit(request, f"ask:{user.id}")
    data = await read_body(request, AgentInput)
    result = await run_in_threadpool(agent_service(request).run, user, data.request)
    services(request).metrics.inc("agent_runs_total", status=result.status)
    return ok(asdict(result))


async def confirm(request: Request) -> JSONResponse:
    user = await current_user(request)
    limit(request, f"write:{user.id}")
    data = await read_body(request, ConfirmInput)
    ticket = await run_in_threadpool(agent_service(request).confirm, user, data.token)
    return ok(ticket, 201)


async def list_tickets(request: Request) -> JSONResponse:
    user = await current_user(request)
    return ok({"tickets": ticket_service(request).list_for(user)})


async def create_ticket(request: Request) -> JSONResponse:
    user = await current_user(request)
    limit(request, f"write:{user.id}")
    data = await read_body(request, TicketInput)
    key = request.headers.get("idempotency-key", "")
    ticket = await run_in_threadpool(
        ticket_service(request).create, user, data.title, data.body, key
    )
    return ok(ticket, 201 if ticket["created"] else 200)


routes = [
    Route("/api/agent", run_agent, methods=["POST"]),
    Route("/api/agent/confirm", confirm, methods=["POST"]),
    Route("/api/tickets", list_tickets, methods=["GET"]),
    Route("/api/tickets", create_ticket, methods=["POST"]),
]
