"""Questions, feedback and documents."""

from dataclasses import asdict
from typing import Literal

from pydantic import Field
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from app import repo
from app.api.deps import Input, current_user, limit, ok, read_body, services
from app.domain import NotFound
from app.ingest import ingest_document
from app.security import require_role


class AskInput(Input):
    question: str = Field(max_length=2000)


class FeedbackInput(Input):
    interaction_id: str = Field(max_length=64)
    rating: Literal[-1, 1]


class DocumentInput(Input):
    id: str = Field(max_length=61)
    title: str = Field(max_length=120)
    department: str = Field(max_length=61)
    body: str = Field(max_length=50_000)


async def ask(request: Request) -> JSONResponse:
    user = await current_user(request)
    limit(request, f"ask:{user.id}")
    data = await read_body(request, AskInput)
    app = services(request)
    answer = await run_in_threadpool(app.rag.ask, user, data.question)
    app.metrics.inc("answers_total", status=answer.status)
    app.metrics.inc("model_tokens_total", answer.input_tokens, direction="input")
    app.metrics.inc("model_tokens_total", answer.output_tokens, direction="output")
    if answer.cached:
        app.metrics.inc("cache_hits_total")
    return ok(asdict(answer))


async def feedback(request: Request) -> JSONResponse:
    user = await current_user(request)
    data = await read_body(request, FeedbackInput)
    app = services(request)
    with app.db.session(write=True) as conn:
        own = conn.execute(
            "SELECT 1 FROM interactions WHERE id = ? AND user_id = ?",
            (data.interaction_id, user.id),
        ).fetchone()
        if not own:  # users may rate only their own answers
            raise NotFound("No such answer.")
        conn.execute(
            "INSERT INTO feedback VALUES (?, ?, ?, ?) ON CONFLICT (interaction_id, user_id)"
            " DO UPDATE SET rating = excluded.rating",
            (data.interaction_id, user.id, data.rating, app.clock()),
        )
    return ok({"saved": True})


async def documents(request: Request) -> JSONResponse:
    user = await current_user(request)
    with services(request).db.session() as conn:
        rows = repo.list_documents(conn, user)
    return ok({"documents": [dict(row) for row in rows]})


async def save_document(request: Request) -> JSONResponse:
    user = await current_user(request)
    require_role(user, "admin")
    limit(request, f"write:{user.id}")
    data = await read_body(request, DocumentInput)
    app = services(request)
    result = await run_in_threadpool(
        ingest_document,
        app.db,
        app.embedder,
        user.tenant_id,
        user.id,
        data.id,
        data.title,
        data.department,
        data.body,
        app.clock(),
    )
    return ok({"result": result}, 201 if result == "created" else 200)


routes = [
    Route("/api/ask", ask, methods=["POST"]),
    Route("/api/feedback", feedback, methods=["POST"]),
    Route("/api/documents", documents, methods=["GET"]),
    Route("/api/documents", save_document, methods=["POST"]),
]
