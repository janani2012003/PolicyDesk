"""Token costs and a monthly budget per organisation."""

import datetime as dt
import sqlite3

from app.config import Settings


def cost_usd(input_tokens: int, output_tokens: int, settings: Settings) -> float:
    return (
        input_tokens * settings.price_input_per_million
        + output_tokens * settings.price_output_per_million
    ) / 1_000_000


def month_start(now: float) -> float:
    moment = dt.datetime.fromtimestamp(now, dt.UTC)
    return moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()


def tokens_this_month(conn: sqlite3.Connection, tenant_id: str, now: float) -> int:
    row = conn.execute(
        "SELECT COALESCE(SUM(input_tokens + output_tokens), 0) AS total "
        "FROM interactions WHERE tenant_id = ? AND created_at >= ?",
        (tenant_id, month_start(now)),
    ).fetchone()
    return int(row["total"])
