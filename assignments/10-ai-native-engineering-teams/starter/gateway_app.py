"""AI-Native Teams - LLM gateway, task-aware routing, fallback, and cost tracking.

Routes two tasks of different difficulty through a single LiteLLM gateway choke point:
  - easy: sentiment classification -> EASY_MODEL (fast, cheap/local)
  - hard: bug explanation & fix    -> HARD_MODEL (stronger reasoning model)

All model IDs and provider credentials are read from environment variables (never
hardcoded or committed). On primary model error or timeout, `call_model_with_metadata`
falls back once to `FALLBACK_MODEL` with an explicit loop guard.

Setup:
    pip install -r requirements.txt
    ollama serve  # if using local ollama/* models
Run:
    python gateway_app.py
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import asdict, dataclass
from typing import Any

import litellm

# Silence noisy LiteLLM debug banners during normal runs
litellm.suppress_debug_info = True

logger = logging.getLogger("llm_gateway")

# Configurable via environment variables; defaults use three distinct local Ollama models
# so the entire routing + fallback setup runs at $0 with zero committed API keys.
EASY_MODEL = os.getenv("EASY_MODEL", "ollama/qwen2.5:0.5b")
HARD_MODEL = os.getenv("HARD_MODEL", "ollama/qwen2.5:3b")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "ollama/qwen2.5:1.5b")
OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
TIMEOUT_SECONDS = float(os.getenv("GATEWAY_TIMEOUT_SECONDS", "60"))

# Reference hosted pricing (USD per 1M tokens) used to compute equivalent cloud cost
# alongside actual $0 local cost. Prices reflect published OpenAI tier rates:
#   - Small/cheap tier (gpt-4o-mini): $0.15 / 1M input, $0.60 / 1M output
#   - Mid fallback tier (gpt-4.1-mini): $0.40 / 1M input, $1.60 / 1M output
#   - Strong tier (gpt-4o): $2.50 / 1M input, $10.00 / 1M output
HOSTED_EQUIVALENT_RATES: dict[str, tuple[float, float]] = {
    "easy": (0.15, 0.60),
    "fallback": (0.40, 1.60),
    "hard": (2.50, 10.00),
}


@dataclass(frozen=True)
class CallResult:
    """Structured telemetry returned for every routed model invocation."""

    task: str
    requested_model: str
    model_used: str
    used_fallback: bool
    fallback_reason: str | None
    content: str
    latency_s: float
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    actual_cost_usd: float
    hosted_equivalent_cost_usd: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def is_local_model(model: str) -> bool:
    """Return True if the LiteLLM model identifier targets a local Ollama server."""
    return model.startswith(("ollama/", "ollama_chat/"))


def estimate_hosted_cost_usd(
    tier: str, prompt_tokens: int, completion_tokens: int
) -> float:
    """Compute equivalent hosted-provider cost (USD) from measured token counts."""
    in_rate, out_rate = HOSTED_EQUIVALENT_RATES.get(
        tier, HOSTED_EQUIVALENT_RATES["hard"]
    )
    return (prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000.0


def _compute_actual_cost(model: str, response: Any) -> float:
    """Return actual USD cost for a completion ($0.0 for local Ollama models)."""
    if is_local_model(model):
        return 0.0
    try:
        return float(litellm.completion_cost(completion_response=response))
    except Exception:  # noqa: BLE001
        return 0.0


def _extract_usage(response: Any) -> tuple[int, int, int]:
    """Safely extract (prompt_tokens, completion_tokens, total_tokens) from LiteLLM."""
    usage = getattr(response, "usage", None)
    if usage is None and isinstance(response, dict):
        usage = response.get("usage")
    if usage is None:
        return 0, 0, 0

    def _get(key: str) -> int:
        if isinstance(usage, dict):
            return int(usage.get(key) or 0)
        return int(getattr(usage, key, 0) or 0)

    prompt_t = _get("prompt_tokens")
    comp_t = _get("completion_tokens")
    total_t = _get("total_tokens") or (prompt_t + comp_t)
    return prompt_t, comp_t, total_t


def _extract_content(response: Any) -> str:
    """Safely extract assistant message text from a LiteLLM response."""
    if isinstance(response, dict):
        return str(response["choices"][0]["message"]["content"]).strip()
    return str(response.choices[0].message.content).strip()


def _invoke_once(model: str, prompt: str, timeout: float) -> Any:
    """Perform a single LiteLLM completion call."""
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "timeout": timeout,
        "temperature": 0.0,
    }
    if is_local_model(model):
        kwargs["api_base"] = OLLAMA_API_BASE
    return litellm.completion(**kwargs)


def call_model_with_metadata(
    model: str,
    prompt: str,
    *,
    task: str = "custom",
    fallback_model: str | None = None,
    timeout: float | None = None,
) -> CallResult:
    """Single choke point for all model calls: invoke, measure, log, and fall back once."""
    resolved_fallback = FALLBACK_MODEL if fallback_model is None else fallback_model
    effective_timeout = TIMEOUT_SECONDS if timeout is None else timeout
    attempted: set[str] = set()
    started = time.perf_counter()

    def _finish(
        used_model: str,
        resp: Any,
        used_fb: bool,
        fb_reason: str | None,
    ) -> CallResult:
        latency_s = time.perf_counter() - started
        prompt_t, comp_t, total_t = _extract_usage(resp)
        actual_cost = _compute_actual_cost(used_model, resp)
        tier = "fallback" if used_fb else (task if task in ("easy", "hard") else "hard")
        hosted_cost = (
            actual_cost
            if not is_local_model(used_model) and actual_cost > 0
            else estimate_hosted_cost_usd(tier, prompt_t, comp_t)
        )
        return CallResult(
            task=task,
            requested_model=model,
            model_used=used_model,
            used_fallback=used_fb,
            fallback_reason=fb_reason,
            content=_extract_content(resp),
            latency_s=latency_s,
            prompt_tokens=prompt_t,
            completion_tokens=comp_t,
            total_tokens=total_t,
            actual_cost_usd=actual_cost,
            hosted_equivalent_cost_usd=hosted_cost,
        )

    attempted.add(model)
    try:
        response = _invoke_once(model, prompt, effective_timeout)
        return _finish(model, response, False, None)
    except Exception as primary_exc:
        reason = f"{type(primary_exc).__name__}: {primary_exc}"
        logger.warning("Primary model %s failed (%s)", model, reason)

        # Loop guard: never retry a model already attempted, and require a distinct fallback
        if not resolved_fallback or resolved_fallback in attempted:
            raise

        attempted.add(resolved_fallback)
        logger.info("Falling back from %s to %s", model, resolved_fallback)
        fallback_resp = _invoke_once(resolved_fallback, prompt, effective_timeout)
        return _finish(resolved_fallback, fallback_resp, True, reason)


def call_model(model: str, prompt: str) -> str:
    """Single choke point returning only text content (starter-compatible signature)."""
    return call_model_with_metadata(model, prompt).content


def resolve_model_for_task(task: str) -> str:
    """Map task difficulty label to its configured model."""
    normalized = task.strip().lower()
    if normalized == "easy":
        return EASY_MODEL
    if normalized == "hard":
        return HARD_MODEL
    raise ValueError(f"Unknown task {task!r}; expected 'easy' or 'hard'.")


def route_with_metadata(task: str, prompt: str) -> CallResult:
    """Route a task to its configured model and return full telemetry."""
    model = resolve_model_for_task(task)
    result = call_model_with_metadata(model, prompt, task=task.strip().lower())
    fb_tag = f" fallback_from={result.requested_model}" if result.used_fallback else ""
    print(
        f"[{result.task}] model={result.model_used} "
        f"latency={result.latency_s:.2f}s "
        f"tokens={result.prompt_tokens}+{result.completion_tokens} "
        f"cost=${result.actual_cost_usd:.6f}{fb_tag}"
    )
    return result


def route(task: str, prompt: str) -> str:
    """Route easy tasks to EASY_MODEL and hard tasks to HARD_MODEL."""
    return route_with_metadata(task, prompt).content


# --- The two tasks -----------------------------------------------------------------
def classify_sentiment(review: str) -> str:  # EASY
    return route(
        "easy",
        "Classify the sentiment of the following review. "
        "Reply with exactly one lowercase word (positive, negative, or neutral): "
        f"{review}",
    )


def explain_bug(code: str) -> str:  # HARD
    return route(
        "hard",
        "Explain the bug in this Python code concisely (2-4 sentences) "
        f"and show a corrected snippet:\n```python\n{code}\n```",
    )


if __name__ == "__main__":
    print(
        "Sentiment:",
        classify_sentiment("This product totally changed my morning routine!"),
    )
    print(
        "Bug fix:\n",
        explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"),
    )
