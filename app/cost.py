"""Token usage and model cost accounting."""

import calendar
from datetime import datetime, timezone


def cost_usd(input_tokens: int, output_tokens: int, settings) -> float:
    """Calculate model cost in USD."""
    input_cost = input_tokens * settings.price_input_per_million / 1_000_000
    output_cost = output_tokens * settings.price_output_per_million / 1_000_000
    return input_cost + output_cost


def month_start(now: float) -> float:
    """Return the Unix timestamp for the start of the current UTC month."""
    current = datetime.fromtimestamp(now, tz=timezone.utc)
    beginning = current.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return beginning.timestamp()


def tokens_this_month(conn, tenant_id: str, now: float) -> int:
    """Count input and output tokens used by a tenant this month."""
    start = month_start(now)
    row = conn.execute(
        """
        SELECT COALESCE(SUM(input_tokens + output_tokens), 0) AS total
        FROM interactions
        WHERE tenant_id = ? AND created_at >= ?
        """,
        (tenant_id, start),
    ).fetchone()
    return int(row["total"])
