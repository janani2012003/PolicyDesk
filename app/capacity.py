from dataclasses import dataclass


@dataclass(frozen=True)
class Load:
    users: int = 10000
    daily_active_share: float = 0.2
    questions_per_active_user: float = 5
    peak_hour_share: float = 0.15
    burst_factor: float = 5
    input_tokens: int = 3000
    output_tokens: int = 500
    model_seconds: float = 2.0
    cache_hit_share: float = 0.0
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5


def estimate(load: Load) -> dict[str, float]:
    # Calculate total questions asked per day.
    questions = (
        load.users
        * load.daily_active_share
        * load.questions_per_active_user
    )

    # Calculate requests per second during the peak hour.
    peak = questions * load.peak_hour_share / 3600

    # Calculate burst traffic during sudden spikes.
    burst = peak * load.burst_factor

    # Exclude cached requests from model calls.
    calls = questions * (1 - load.cache_hit_share)

    # Calculate total input tokens per day.
    input_tokens = calls * load.input_tokens

    # Calculate total output tokens per day.
    output_tokens = calls * load.output_tokens

    # Calculate daily model cost using per-million-token prices.
    model_cost_per_day = (
        input_tokens * load.price_input_per_million
        + output_tokens * load.price_output_per_million
    ) / 1_000_000

    # Little's Law: concurrent calls = arrival rate × processing time.
    model_calls_in_flight = (
        burst * (1 - load.cache_hit_share) * load.model_seconds
    )

    # Estimate monthly cost using 30 days.
    model_cost_per_month = model_cost_per_day * 30

    return {
        "questions_per_day": float(questions),
        "average_per_second": float(questions / 86_400),
        "peak_per_second": float(peak),
        "burst_per_second": float(burst),
        "model_calls_in_flight": float(model_calls_in_flight),
        "input_tokens_per_day": float(input_tokens),
        "output_tokens_per_day": float(output_tokens),
        "model_cost_per_day": float(model_cost_per_day),
        "model_cost_per_month": float(model_cost_per_month),
    }


def price_per_user(
    model_month: float,
    fixed_month: float,
    users: int,
    gross_margin: float,
) -> dict[str, float]:
    if users <= 0:
        raise ValueError("users must be greater than zero")

    if gross_margin < 0 or gross_margin >= 1:
        raise ValueError("gross_margin must be in the range [0, 1)")

    # Calculate total monthly operating cost.
    total_monthly_cost = model_month + fixed_month

    # Calculate monthly cost allocated to each user.
    cost_per_user = total_monthly_cost / users

    # Calculate selling price for the requested gross margin.
    selling_price = cost_per_user / (1 - gross_margin)

    return {
        "cost_per_user": float(cost_per_user),
        "price_per_user": float(selling_price),
    }