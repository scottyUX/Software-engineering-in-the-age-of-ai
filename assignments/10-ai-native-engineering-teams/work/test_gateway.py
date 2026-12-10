"""Routing and fallback tests. No network: litellm.completion is replaced by a fake."""

import pytest

import gateway_app as gw


def fake_completion(fail_models=(), calls=None):
    def _complete(model, messages, **kwargs):
        if calls is not None:
            calls.append(model)
        if model in fail_models:
            raise TimeoutError(f"{model} timed out")
        return {
            "choices": [{"message": {"content": f" answer from {model} "}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        }

    return _complete


@pytest.fixture
def calls(monkeypatch):
    seen = []
    monkeypatch.setattr(gw.litellm, "completion", fake_completion(calls=seen))
    monkeypatch.setattr(gw.litellm, "completion_cost", lambda **kw: 0.0)
    return seen


def test_easy_task_uses_easy_model(calls):
    r = gw.classify_sentiment("great")
    assert calls == [gw.EASY_MODEL]
    assert r.model == gw.EASY_MODEL and not r.fell_back
    assert r.text == f"answer from {gw.EASY_MODEL}"


def test_hard_task_uses_hard_model(calls):
    r = gw.explain_bug("x = 1/0")
    assert calls == [gw.HARD_MODEL]
    assert r.model == gw.HARD_MODEL


def test_unknown_task_rejected(calls):
    with pytest.raises(ValueError, match="unknown task"):
        gw.route("medium", "hi")


def test_primary_failure_falls_back_once(monkeypatch):
    seen = []
    monkeypatch.setattr(gw, "FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(gw.litellm, "completion", fake_completion({"primary"}, seen))
    monkeypatch.setattr(gw.litellm, "completion_cost", lambda **kw: 0.0)
    r = gw.call_model("primary", "hi")
    assert seen == ["primary", "fallback-model"]
    assert r.model == "fallback-model" and r.fell_back
    assert "timed out" in r.error


def test_no_loop_when_fallback_also_fails(monkeypatch):
    seen = []
    monkeypatch.setattr(gw, "FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(
        gw.litellm, "completion", fake_completion({"primary", "fallback-model"}, seen)
    )
    with pytest.raises(TimeoutError):
        gw.call_model("primary", "hi")
    assert seen == ["primary", "fallback-model"]  # exactly two attempts, no loop


def test_failing_fallback_model_is_not_retried_on_itself(monkeypatch):
    seen = []
    monkeypatch.setattr(gw, "FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(gw.litellm, "completion", fake_completion({"fallback-model"}, seen))
    with pytest.raises(TimeoutError):
        gw.call_model("fallback-model", "hi")
    assert seen == ["fallback-model"]


def test_unpriced_model_costs_zero(monkeypatch):
    monkeypatch.setattr(gw.litellm, "completion", fake_completion())

    def no_price(**kw):
        raise ValueError("model not mapped")

    monkeypatch.setattr(gw.litellm, "completion_cost", no_price)
    assert gw.call_model("ollama/x", "hi").cost_usd == 0.0
