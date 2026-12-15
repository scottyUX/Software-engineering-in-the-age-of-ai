"""Unit tests for routing + fallback. litellm is faked, so no Ollama or API key is needed."""
import pytest

import gateway_app as gw


def fake_response(text="positive", pt=12, ct=1):
    return {"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": pt, "completion_tokens": ct}}


class CallLog(list):
    fake = None


@pytest.fixture
def calls(monkeypatch):
    log = CallLog()

    def fake(model, prompt, timeout, max_tokens):
        log.append((model, timeout, max_tokens))
        behaviour = fake.behaviour.get(model, "ok")
        if behaviour == "fail":
            raise TimeoutError(f"{model} timed out")
        return fake_response()

    fake.behaviour = {}
    monkeypatch.setattr(gw, "_complete", fake)
    log.fake = fake
    return log


def test_easy_task_goes_to_easy_model(calls):
    r = gw.route("easy", "Reply with one word: great")
    assert r.model == gw.EASY_MODEL and not r.fell_back
    assert calls[0] == (gw.EASY_MODEL, gw.TIMEOUTS["easy"], gw.MAX_TOKENS["easy"])


def test_hard_task_goes_to_hard_model(calls):
    r = gw.route("hard", "Explain the bug")
    assert r.model == gw.HARD_MODEL
    assert calls[0][0] == gw.HARD_MODEL


def test_unknown_task_is_rejected():
    with pytest.raises(ValueError):
        gw.pick_model("medium")


def test_primary_error_falls_back_once(calls):
    calls.fake.behaviour[gw.HARD_MODEL] = "fail"
    r = gw.route("hard", "Explain the bug")
    assert r.fell_back and r.primary == gw.HARD_MODEL and r.model == gw.FALLBACK_MODEL
    assert [c[0] for c in calls] == [gw.HARD_MODEL, gw.FALLBACK_MODEL]
    assert "timed out" in r.errors[0]


def test_fallback_failure_raises_instead_of_looping(calls):
    calls.fake.behaviour[gw.HARD_MODEL] = "fail"
    calls.fake.behaviour[gw.FALLBACK_MODEL] = "fail"
    with pytest.raises(gw.GatewayError):
        gw.call_model(gw.HARD_MODEL, "x", "hard")
    assert len(calls) == 2  # primary + one fallback attempt, never more


def test_primary_equal_to_fallback_does_not_retry_itself(calls):
    calls.fake.behaviour[gw.FALLBACK_MODEL] = "fail"
    with pytest.raises(gw.GatewayError):
        gw.call_model(gw.FALLBACK_MODEL, "x", "easy")
    assert len(calls) == 1


def test_tasks_return_text(calls):
    assert gw.classify_sentiment("love it") == "positive"
    assert gw.explain_bug("x = 1/0") == "positive"  # fake model text, just checks plumbing
