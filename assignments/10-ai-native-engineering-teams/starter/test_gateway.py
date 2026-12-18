"""Offline tests for routing and fallback (no model is called: litellm is mocked)."""
from unittest import mock

import pytest

import gateway_app as gw


def fake_response(text="ok"):
    resp = mock.MagicMock()
    resp.__getitem__.side_effect = lambda k: {"choices": [{"message": {"content": text}}]}[k]
    resp.usage = mock.Mock(prompt_tokens=10, completion_tokens=2)
    return resp


def test_easy_task_goes_to_easy_model():
    assert gw.pick_model("easy") == gw.EASY_MODEL


def test_hard_task_goes_to_hard_model():
    assert gw.pick_model("hard") == gw.HARD_MODEL


def test_unknown_task_goes_to_strong_model():
    assert gw.pick_model("something-new") == gw.HARD_MODEL


def test_primary_error_falls_back_once():
    calls = []

    def complete(model, prompt):
        calls.append(model)
        if model == gw.HARD_MODEL:
            raise TimeoutError("primary timed out")
        return fake_response("fallback answer")

    with mock.patch.object(gw, "_complete", side_effect=complete):
        r = gw.call_model(gw.HARD_MODEL, "hi")
    assert calls == [gw.HARD_MODEL, gw.FALLBACK_MODEL]
    assert r["text"] == "fallback answer"
    assert r["model"] == gw.FALLBACK_MODEL
    assert r["fell_back_from"] == gw.HARD_MODEL


def test_fallback_failure_raises_instead_of_looping():
    with mock.patch.object(gw, "_complete", side_effect=ConnectionError("down")) as m:
        with pytest.raises(gw.GatewayError):
            gw.call_model(gw.HARD_MODEL, "hi")
    assert m.call_count == 2  # primary + one fallback, never more


def test_fallback_model_as_primary_is_not_retried_on_itself():
    with mock.patch.object(gw, "_complete", side_effect=ConnectionError("down")) as m:
        with pytest.raises(gw.GatewayError):
            gw.call_model(gw.FALLBACK_MODEL, "hi")
    assert m.call_count == 1
