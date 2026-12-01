"""Model adapters, retries and the circuit breaker."""

import pytest
import requests

from app.config import Settings
from app.domain import Completion, ProviderError
from app.providers import (
    GeminiModel,
    OfflineModel,
    OpenAICompatibleModel,
    ResilientModel,
    build_model,
)
from app.resilience import CircuitBreaker, retry


class Reply:
    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def json(self):
        return self.data


def fake_post(data, status=200):
    return lambda url, **kwargs: Reply(data, status)


@pytest.mark.req("NFR-MNT-01")
def test_gemini_reply_is_read_and_thinking_tokens_counted():
    data = {
        "steps": [{"type": "model_output", "content": [{"type": "text", "text": "Hi [1]"}]}],
        "usage": {
            "total_input_tokens": 7,
            "total_output_tokens": 23,
            "total_thought_tokens": 49,
        },
    }
    reply = GeminiModel("k", "m", fake_post(data)).complete("s", "u")
    assert (reply.text, reply.input_tokens, reply.output_tokens) == ("Hi [1]", 7, 72)


@pytest.mark.req("NFR-MNT-01")
def test_openai_style_reply_is_read():
    data = {
        "choices": [{"message": {"content": "Yes"}}],
        "usage": {"prompt_tokens": 5, "completion_tokens": 1},
    }
    model = OpenAICompatibleModel("https://x.example", "k", "m", fake_post(data))
    assert model.complete("s", "u") == Completion("Yes", 5, 1, "m")


@pytest.mark.req("NFR-REL-02")
@pytest.mark.parametrize("status,retryable", [(429, True), (503, True), (401, False)])
def test_errors_are_sorted(status, retryable):
    with pytest.raises(ProviderError) as error:
        GeminiModel("k", "m", fake_post({}, status)).complete("s", "u")
    assert error.value.retryable is retryable


@pytest.mark.req("NFR-REL-02")
def test_timeout_becomes_a_provider_error():
    def post(url, **kwargs):
        raise requests.Timeout()

    with pytest.raises(ProviderError):
        GeminiModel("k", "m", post).complete("s", "u")


@pytest.mark.req("NFR-REL-02")
def test_retry_waits_longer_each_time():
    waits, calls = [], []

    def work():
        calls.append(1)
        if len(calls) < 3:
            raise ProviderError("busy")
        return "done"

    assert retry(work, attempts=3, base_delay=1, sleep=waits.append) == "done"
    assert len(waits) == 2 and 0.5 <= waits[0] <= 1.5 and 1 <= waits[1] <= 3


@pytest.mark.req("NFR-REL-02")
def test_a_refused_request_is_not_retried():
    calls = []

    def work():
        calls.append(1)
        raise ProviderError("bad key", retryable=False)

    with pytest.raises(ProviderError):
        retry(work, sleep=lambda s: None)
    assert len(calls) == 1


@pytest.mark.req("NFR-REL-03")
def test_circuit_opens_then_recovers(clock):
    breaker = CircuitBreaker(failure_threshold=2, reset_seconds=30, clock=clock)
    calls = []

    def broken():
        calls.append(1)
        raise ProviderError("down")

    for _ in range(4):
        with pytest.raises(ProviderError):
            breaker.call(broken)
    assert len(calls) == 2 and breaker.state == "open"  # later calls never left
    clock.now += 31
    assert breaker.state == "half-open"
    assert breaker.call(lambda: "ok") == "ok" and breaker.state == "closed"


@pytest.mark.req("NFR-REL-03")
def test_a_failed_trial_opens_the_circuit_again(clock):
    breaker = CircuitBreaker(failure_threshold=1, reset_seconds=10, clock=clock)

    def broken():
        raise ProviderError("down")

    with pytest.raises(ProviderError):
        breaker.call(broken)
    clock.now += 11
    with pytest.raises(ProviderError):
        breaker.call(broken)
    assert breaker.state == "open"


@pytest.mark.req("NFR-MNT-01")
def test_factory_wraps_real_providers():
    assert isinstance(build_model(Settings()), OfflineModel)
    real = build_model(Settings(llm_provider="gemini", llm_api_key="k"))
    assert isinstance(real, ResilientModel)
    with pytest.raises(RuntimeError):
        build_model(Settings(llm_provider="mystery"))


def test_offline_model_says_when_it_does_not_know():
    user = '<source id="1">Cats sleep.</source>\n<question>What is the tax rate?</question>'
    assert OfflineModel().complete("s", user).text == "NOT_FOUND"
