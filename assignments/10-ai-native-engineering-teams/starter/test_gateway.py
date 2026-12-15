"""Regression tests for routing, fallback, and measurement logic.

litellm.completion is replaced with a fake so these tests are fast, offline and
deterministic. Real-model behaviour is verified separately by benchmark.py and
fallback_check.py (no mocks there).
"""
import litellm
import pytest

import benchmark as bm
import gateway_app as gw

EASY, HARD, FALLBACK = "ollama/easy-model", "ollama/hard-model", "ollama/fallback-model"


def fake_response(text="positive", prompt_tokens=10, completion_tokens=2, usage=True):
    resp = {"choices": [{"message": {"content": text}}]}
    if usage:
        resp["usage"] = {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens}
    return resp


class FakeLLM:
    """Records every model asked; `behaviour` maps model -> response or exception."""

    def __init__(self, behaviour):
        self.behaviour = behaviour
        self.calls = []

    def __call__(self, model, messages, timeout, **kwargs):
        self.calls.append({"model": model, "timeout": timeout, **kwargs})
        outcome = self.behaviour.get(model, fake_response())
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


@pytest.fixture
def models(monkeypatch):
    monkeypatch.setattr(gw, "EASY_MODEL", EASY)
    monkeypatch.setattr(gw, "HARD_MODEL", HARD)
    monkeypatch.setattr(gw, "FALLBACK_MODEL", FALLBACK)


def install(monkeypatch, behaviour):
    fake = FakeLLM(behaviour)
    monkeypatch.setattr(gw.litellm, "completion", fake)
    return fake


# 1. Easy task -> EASY_MODEL
def test_easy_task_routes_to_easy_model(models, monkeypatch):
    fake = install(monkeypatch, {})
    res = gw.route("easy", "Reply with one word: great", verbose=False)
    assert [c["model"] for c in fake.calls] == [EASY]
    assert res.requested_model == EASY and res.model_used == EASY
    assert gw.classify_sentiment("great") == "positive"
    assert fake.calls[-1]["model"] == EASY


# 2. Hard task -> HARD_MODEL
def test_hard_task_routes_to_hard_model(models, monkeypatch):
    fake = install(monkeypatch, {HARD: fake_response("Division by zero; guard empty list.")})
    res = gw.route("hard", "Explain the bug", verbose=False)
    assert [c["model"] for c in fake.calls] == [HARD]
    assert res.model_used == HARD and not res.fallback_used
    gw.explain_bug("def avg(xs): ...")
    assert fake.calls[-1]["model"] == HARD


def test_task_aliases_and_always_strong_policy(models, monkeypatch):
    install(monkeypatch, {})
    assert gw.select_model("sentiment") == EASY
    assert gw.select_model("bug-explanation") == HARD
    assert gw.select_model("easy", policy="always_strong") == HARD
    with pytest.raises(ValueError, match="Unsupported policy"):
        gw.select_model("easy", policy="random")


def test_models_are_configurable_via_env(monkeypatch):
    import importlib
    monkeypatch.setenv("EASY_MODEL", "ollama/custom-small")
    monkeypatch.setenv("HARD_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("FALLBACK_MODEL", "ollama/custom-fallback")
    monkeypatch.setenv("GATEWAY_TIMEOUT_S", "7")
    reloaded = importlib.reload(gw)
    try:
        assert (reloaded.EASY_MODEL, reloaded.HARD_MODEL, reloaded.FALLBACK_MODEL) == (
            "ollama/custom-small", "gpt-4o-mini", "ollama/custom-fallback")
        assert reloaded.TIMEOUT_S == 7.0
    finally:
        for name in ("EASY_MODEL", "HARD_MODEL", "FALLBACK_MODEL", "GATEWAY_TIMEOUT_S"):
            monkeypatch.delenv(name)
        importlib.reload(gw)


def test_sentiment_prompt_version_is_configurable(monkeypatch):
    import importlib
    assert gw.SENTIMENT_PROMPT == gw.PROMPT_VARIANTS["v1_starter"]  # default = starter prompt
    assert all("{review}" in p for p in gw.PROMPT_VARIANTS.values())
    monkeypatch.setenv("SENTIMENT_PROMPT_VERSION", "v2_defined")
    try:
        assert importlib.reload(gw).SENTIMENT_PROMPT == gw.PROMPT_VARIANTS["v2_defined"]
    finally:
        monkeypatch.delenv("SENTIMENT_PROMPT_VERSION")
        importlib.reload(gw)


# 3. Primary succeeds -> fallback not called
def test_no_fallback_when_primary_succeeds(models, monkeypatch):
    fake = install(monkeypatch, {})
    res = gw.call_model(HARD, "prompt")
    assert [c["model"] for c in fake.calls] == [HARD]
    assert res.fallback_used is False
    assert len(res.attempts) == 1 and res.attempts[0]["ok"]


# 4. Primary error -> fallback called once
def test_fallback_on_primary_error(models, monkeypatch):
    fake = install(monkeypatch, {HARD: RuntimeError("model not found"),
                                 FALLBACK: fake_response("fallback answer")})
    res = gw.route("hard", "prompt", verbose=False)
    assert [c["model"] for c in fake.calls] == [HARD, FALLBACK]
    assert res.text == "fallback answer"
    assert res.requested_model == HARD and res.model_used == FALLBACK and res.fallback_used
    assert res.attempts[0]["ok"] is False and res.attempts[0]["error_type"] == "RuntimeError"


# 5. Primary timeout -> fallback called
def test_fallback_on_timeout(models, monkeypatch):
    timeout = litellm.Timeout(message="Request timed out", model=HARD, llm_provider="ollama")
    fake = install(monkeypatch, {HARD: timeout})
    res = gw.call_model(HARD, "prompt", timeout=0.5, fallback_timeout=9)
    assert [c["model"] for c in fake.calls] == [HARD, FALLBACK]
    assert [c["timeout"] for c in fake.calls] == [0.5, 9]
    assert res.fallback_used and res.attempts[0]["error_type"] == "timeout"


def test_builtin_timeout_error_is_classified_as_timeout(models, monkeypatch):
    install(monkeypatch, {HARD: TimeoutError("slow")})
    res = gw.call_model(HARD, "prompt")
    assert res.attempts[0]["error_type"] == "timeout"


# 6. Primary == fallback -> no loop, a single attempt
def test_same_primary_and_fallback_does_not_loop(models, monkeypatch):
    fake = install(monkeypatch, {FALLBACK: RuntimeError("down")})
    with pytest.raises(gw.GatewayError) as err:
        gw.call_model(FALLBACK, "prompt")
    assert len(fake.calls) == 1
    assert len(err.value.attempts) == 1


def test_no_internal_retries_requested(models, monkeypatch):
    fake = install(monkeypatch, {})
    gw.call_model(EASY, "prompt")
    assert fake.calls[0]["num_retries"] == 0


# 7. Both fail -> controlled GatewayError, bounded attempts
def test_both_models_fail_raises_gateway_error(models, monkeypatch):
    fake = install(monkeypatch, {HARD: RuntimeError("primary down"),
                                 FALLBACK: ConnectionError("fallback down")})
    with pytest.raises(gw.GatewayError, match="All models failed") as err:
        gw.route("hard", "prompt", verbose=False)
    assert [c["model"] for c in fake.calls] == [HARD, FALLBACK]
    assert [a["model"] for a in err.value.attempts] == [HARD, FALLBACK]
    assert all(a["ok"] is False for a in err.value.attempts)


def test_errors_do_not_leak_secrets(models, monkeypatch):
    monkeypatch.setenv("FAKE_PROVIDER_API_KEY", "supersecretvalue123")
    install(monkeypatch, {
        HARD: RuntimeError("auth failed api_key=sk-abcdefghijklmnop for supersecretvalue123"),
        FALLBACK: RuntimeError("Authorization: Bearer abcdefghijklmnopqrst")})
    with pytest.raises(gw.GatewayError) as err:
        gw.call_model(HARD, "prompt")
    dumped = repr(err.value.attempts) + str(err.value)
    assert "sk-abcdefghijklmnop" not in dumped
    assert "supersecretvalue123" not in dumped
    assert "abcdefghijklmnopqrst" not in dumped
    assert "[REDACTED]" in dumped


# 8. Unsupported task -> ValueError before any model call
def test_unsupported_task_is_rejected(models, monkeypatch):
    fake = install(monkeypatch, {})
    with pytest.raises(ValueError, match="Unsupported task"):
        gw.route("translate", "prompt", verbose=False)
    assert fake.calls == []


# 9. Latency and cost measurement
def test_latency_uses_monotonic_clock_and_is_reported(models, monkeypatch):
    ticks = iter([100.0, 100.0, 102.5, 102.5])
    monkeypatch.setattr(gw.time, "perf_counter", lambda: next(ticks))
    install(monkeypatch, {})
    res = gw.call_model(EASY, "prompt")
    assert res.latency_s == pytest.approx(2.5)
    assert res.attempts[0]["latency_s"] == pytest.approx(2.5)


def test_hosted_model_cost_uses_token_counts(monkeypatch):
    monkeypatch.setitem(gw.PRICE_PER_MTOK, "example/paid-model", (0.15, 0.60))
    cost, source = gw.compute_cost_usd("example/paid-model", 1_000, 500)
    assert cost == pytest.approx((1_000 * 0.15 + 500 * 0.60) / 1_000_000)
    assert source == "PRICE_PER_MTOK"


def test_missing_token_usage_is_not_invented(models, monkeypatch):
    install(monkeypatch, {"gpt-4o-mini": fake_response(usage=False)})
    res = gw.call_model("gpt-4o-mini", "prompt")
    assert res.input_tokens is None and res.output_tokens is None
    assert res.cost_usd is None and res.cost_source.startswith("unknown")


def test_unknown_hosted_model_cost_is_unknown():
    cost, source = gw.compute_cost_usd("nonexistent-provider/model-x", 10, 10)
    assert cost is None and source.startswith("unknown")


# 10. Local model cost is $0
def test_local_model_cost_is_zero(models, monkeypatch):
    install(monkeypatch, {EASY: fake_response(prompt_tokens=47, completion_tokens=2)})
    res = gw.call_model(EASY, "prompt")
    assert (res.input_tokens, res.output_tokens) == (47, 2)
    assert res.cost_usd == 0.0 and res.cost_source.startswith("local")
    assert gw.compute_cost_usd("ollama_chat/llama3.1:8b", 1_000_000, 1_000_000)[0] == 0.0


# --- benchmark summary maths -------------------------------------------------------
def _rec(phase, task, latency, cost=0.0, success=True, fallback=False, **extra):
    base = {"phase": phase, "task": task, "latency_s": latency, "cost_usd": cost,
            "success": success, "fallback_used": fallback, "input_tokens": 10,
            "output_tokens": 5, "model_used": "m" if success else None}
    base.update(extra)
    return base


def test_summary_statistics():
    recs = [_rec("routed", "sentiment", x) for x in (1, 2, 3, 4)]
    recs.append(_rec("routed", "sentiment", None, cost=None, success=False))
    recs.append(_rec("routed", "sentiment", 10, fallback=True))
    s = bm.summarize_group(recs)
    assert (s["requests"], s["successful"], s["failed"], s["fallback_count"]) == (6, 5, 1, 1)
    assert s["avg_latency_s"] == 4.0
    assert s["median_latency_s"] == 3.0
    assert s["p95_latency_s"] == 10
    assert s["total_cost_usd"] == 0.0 and s["avg_cost_per_request_usd"] == 0.0


def test_percentile_nearest_rank():
    assert bm.percentile(list(range(1, 11)), 95) == 10
    assert bm.percentile(list(range(1, 21)), 95) == 19
    assert bm.percentile([], 95) is None


def test_savings_formula_and_zero_baseline():
    assert bm.savings(10.0, 4.0) == {"absolute_usd": 6.0, "percent": 60.0, "note": ""}
    zero = bm.savings(0.0, 0.0)
    assert zero["percent"] is None and "undefined" in zero["note"]


def test_build_summary_comparison_with_paid_costs():
    recs = ([_rec("routed", "sentiment", 1, cost=0.0)] * 2
            + [_rec("routed", "bug-explanation", 5, cost=0.01)] * 2
            + [_rec("baseline", "sentiment", 3, cost=0.002)] * 2)
    comp = bm.build_summary(recs)["comparison"]
    assert comp["routing_total_cost_usd"] == pytest.approx(0.02)
    assert comp["always_strong_total_cost_usd"] == pytest.approx(0.024)
    assert comp["savings"]["percent"] == pytest.approx(16.67)
    assert comp["sentiment_avg_latency_diff_s"] == 2.0


def test_sentiment_parser_and_keyword_check():
    assert bm.parse_sentiment(" Positive.") == "positive"
    assert bm.parse_sentiment("I think this is NEGATIVE") == "negative"
    assert bm.parse_sentiment("no idea") is None
    assert bm.keyword_hit("Use WITH OPEN(...)", ["with open"])


def test_benchmark_has_ten_distinct_inputs_per_task():
    assert len({s[1] for s in bm.SENTIMENT_INPUTS}) == 10
    assert len({b[1] for b in bm.BUG_INPUTS}) == 10
    assert {s[2] for s in bm.SENTIMENT_INPUTS} == {"positive", "negative", "neutral"}
