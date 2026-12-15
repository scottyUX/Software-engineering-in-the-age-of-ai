"""Unit tests for gateway_app.py - routing, fallback, loop guard, and cost tracking.

All LiteLLM completions are mocked so tests run deterministically and offline.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

import gateway_app


def _fake_response(
    content: str, prompt_tokens: int = 20, completion_tokens: int = 10
) -> dict[str, Any]:
    return {
        "choices": [{"message": {"content": content}}],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }


def test_resolve_model_for_task() -> None:
    assert gateway_app.resolve_model_for_task("easy") == gateway_app.EASY_MODEL
    assert gateway_app.resolve_model_for_task("EASY") == gateway_app.EASY_MODEL
    assert gateway_app.resolve_model_for_task("hard") == gateway_app.HARD_MODEL
    with pytest.raises(ValueError, match="Unknown task"):
        gateway_app.resolve_model_for_task("medium")


def test_route_sends_easy_and_hard_to_distinct_models() -> None:
    seen_models: list[str] = []

    def fake_completion(**kwargs: Any) -> dict[str, Any]:
        seen_models.append(kwargs["model"])
        return _fake_response("ok")

    with patch("gateway_app.litellm.completion", side_effect=fake_completion):
        r_easy = gateway_app.route_with_metadata("easy", "Great item")
        r_hard = gateway_app.route_with_metadata("hard", "def f(): pass")

    assert seen_models == [gateway_app.EASY_MODEL, gateway_app.HARD_MODEL]
    assert gateway_app.EASY_MODEL != gateway_app.HARD_MODEL
    assert r_easy.model_used == gateway_app.EASY_MODEL
    assert r_hard.model_used == gateway_app.HARD_MODEL
    assert r_easy.used_fallback is False
    assert r_hard.used_fallback is False


def test_fallback_on_primary_error() -> None:
    calls: list[str] = []

    def fake_completion(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs["model"])
        if len(calls) == 1:
            raise RuntimeError("Primary provider 503")
        return _fake_response(
            "recovered output", prompt_tokens=30, completion_tokens=15
        )

    with patch("gateway_app.litellm.completion", side_effect=fake_completion):
        result = gateway_app.call_model_with_metadata(
            "openai/gpt-4o",
            "explain bug",
            task="hard",
            fallback_model="ollama/qwen2.5:1.5b",
        )

    assert calls == ["openai/gpt-4o", "ollama/qwen2.5:1.5b"]
    assert result.used_fallback is True
    assert result.model_used == "ollama/qwen2.5:1.5b"
    assert result.content == "recovered output"
    assert result.fallback_reason is not None
    assert "RuntimeError" in result.fallback_reason
    assert result.actual_cost_usd == 0.0


def test_fallback_on_timeout() -> None:
    calls: list[str] = []

    def fake_completion(**kwargs: Any) -> dict[str, Any]:
        calls.append(kwargs["model"])
        if len(calls) == 1:
            raise TimeoutError("Request timed out after 60s")
        return _fake_response("positive", prompt_tokens=15, completion_tokens=2)

    with patch("gateway_app.litellm.completion", side_effect=fake_completion):
        result = gateway_app.call_model_with_metadata(
            gateway_app.HARD_MODEL,
            "classify",
            task="easy",
            fallback_model=gateway_app.FALLBACK_MODEL,
        )

    assert calls == [gateway_app.HARD_MODEL, gateway_app.FALLBACK_MODEL]
    assert result.used_fallback is True
    assert result.content == "positive"


def test_loop_guard_prevents_infinite_retry_when_primary_equals_fallback() -> None:
    mock_completion = MagicMock(side_effect=RuntimeError("Model down"))

    with (
        patch("gateway_app.litellm.completion", mock_completion),
        pytest.raises(RuntimeError, match="Model down"),
    ):
        gateway_app.call_model_with_metadata(
            gateway_app.FALLBACK_MODEL,
            "hello",
            fallback_model=gateway_app.FALLBACK_MODEL,
        )

    # Must invoke LiteLLM exactly once - never retry the same model
    assert mock_completion.call_count == 1


def test_double_failure_raises_after_single_fallback() -> None:
    mock_completion = MagicMock(
        side_effect=[RuntimeError("Primary failed"), RuntimeError("Fallback failed")]
    )

    with (
        patch("gateway_app.litellm.completion", mock_completion),
        pytest.raises(RuntimeError, match="Fallback failed"),
    ):
        gateway_app.call_model_with_metadata(
            gateway_app.HARD_MODEL,
            "hello",
            fallback_model=gateway_app.FALLBACK_MODEL,
        )

    assert mock_completion.call_count == 2


def test_cost_calculation_local_vs_hosted() -> None:
    assert gateway_app.is_local_model("ollama/qwen2.5:0.5b") is True
    assert gateway_app.is_local_model("gpt-4o") is False

    # Easy tier: $0.15/1M input, $0.60/1M output
    easy_cost = gateway_app.estimate_hosted_cost_usd("easy", 1000, 100)
    assert easy_cost == pytest.approx(0.00021)

    # Hard tier: $2.50/1M input, $10.00/1M output
    hard_cost = gateway_app.estimate_hosted_cost_usd("hard", 1000, 100)
    assert hard_cost == pytest.approx(0.0035)


def test_task_helper_functions() -> None:
    with patch(
        "gateway_app.litellm.completion",
        return_value=_fake_response("positive"),
    ) as mock_comp:
        out = gateway_app.classify_sentiment("Love this app!")
        assert out == "positive"
        assert mock_comp.call_args.kwargs["model"] == gateway_app.EASY_MODEL

    with patch(
        "gateway_app.litellm.completion",
        return_value=_fake_response("Division by zero when xs is empty."),
    ) as mock_comp:
        out = gateway_app.explain_bug("def avg(xs): return sum(xs)/len(xs)")
        assert "Division by zero" in out
        assert mock_comp.call_args.kwargs["model"] == gateway_app.HARD_MODEL
