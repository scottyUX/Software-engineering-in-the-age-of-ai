import gateway_app
import pytest


def _fake_resp(text: str) -> dict:
    return {"choices": [{"message": {"content": text}}]}


def test_route_easy_and_hard(monkeypatch):
    seen_models: list[str] = []

    def fake_completion(model, messages, timeout):
        seen_models.append(model)
        return _fake_resp(f"ok:{model}")

    monkeypatch.setattr(gateway_app.litellm, "completion", fake_completion)

    out_easy = gateway_app.classify_sentiment("Great!")
    out_hard = gateway_app.explain_bug("1 / 0")

    assert out_easy == f"ok:{gateway_app.EASY_MODEL}"
    assert out_hard == f"ok:{gateway_app.HARD_MODEL}"
    assert seen_models == [gateway_app.EASY_MODEL, gateway_app.HARD_MODEL]


def test_route_unknown_task_raises():
    with pytest.raises(ValueError, match="Unknown task"):
        gateway_app.route("medium", "hello")


def test_call_model_falls_back_on_error(monkeypatch):
    calls: list[str] = []

    def fake_completion(model, messages, timeout):
        calls.append(model)
        if model == gateway_app.HARD_MODEL:
            raise TimeoutError("primary timed out")
        return _fake_resp("fallback ok")

    monkeypatch.setattr(gateway_app.litellm, "completion", fake_completion)

    out = gateway_app.call_model(gateway_app.HARD_MODEL, "explain bug")
    assert out == "fallback ok"
    assert calls == [gateway_app.HARD_MODEL, gateway_app.FALLBACK_MODEL]


def test_call_model_loop_guard_when_fallback_fails(monkeypatch):
    calls: list[str] = []

    def fake_completion(model, messages, timeout):
        calls.append(model)
        raise RuntimeError(f"{model} down")

    monkeypatch.setattr(gateway_app.litellm, "completion", fake_completion)

    with pytest.raises(RuntimeError, match="down"):
        gateway_app.call_model(gateway_app.HARD_MODEL, "explain bug")

    # Tried primary once and fallback once — no infinite loop
    assert calls == [gateway_app.HARD_MODEL, gateway_app.FALLBACK_MODEL]


def test_call_model_no_self_fallback_loop(monkeypatch):
    calls: list[str] = []

    def fake_completion(model, messages, timeout):
        calls.append(model)
        raise RuntimeError("fallback down")

    monkeypatch.setattr(gateway_app.litellm, "completion", fake_completion)

    with pytest.raises(RuntimeError, match="fallback down"):
        gateway_app.call_model(gateway_app.FALLBACK_MODEL, "hello")

    assert calls == [gateway_app.FALLBACK_MODEL]
