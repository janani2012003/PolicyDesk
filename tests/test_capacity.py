"""The numbers in the design documents can be checked."""

import pytest

from app.capacity import Load, estimate, price_per_user


@pytest.mark.req("NFR-PERF-03")
def test_capacity_by_hand():
    result = estimate(Load())
    assert result["questions_per_day"] == 10_000
    assert round(result["peak_per_second"], 2) == 0.42
    assert result["input_tokens_per_day"] == 30_000_000
    assert result["output_tokens_per_day"] == 5_000_000
    assert result["model_cost_per_day"] == pytest.approx(21.5)


@pytest.mark.req("NFR-COST-02")
def test_cache_and_short_context_cut_cost():
    base = estimate(Load())["model_cost_per_month"]
    lean = estimate(Load(input_tokens=900, output_tokens=150, cache_hit_share=0.3))
    assert lean["model_cost_per_month"] < base / 4


@pytest.mark.req("NFR-COST-02")
def test_price_gives_the_margin():
    unit = price_per_user(300, 700, 1000, 0.75)
    assert unit == {"cost_per_user": 1.0, "price_per_user": 4.0}
    with pytest.raises(ValueError):
        price_per_user(1, 1, 0, 0.5)
