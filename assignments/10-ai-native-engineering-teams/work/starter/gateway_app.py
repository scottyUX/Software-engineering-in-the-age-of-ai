"""AI-Native Teams — gateway + routing for Week 10 (Parwana Babakarkhil).

Two LLM tasks of different difficulty, both routed through ONE gateway function
(`call_model`) built on LiteLLM, so models can be swapped, routed and measured in one place.

Routing
    easy (sentiment)        -> EASY_MODEL     small local model, $0
    hard (bug explanation)  -> HARD_MODEL     stronger local model, $0
    any primary error/timeout -> FALLBACK_MODEL (tried once, never recursively)

All three run on a local Ollama server, so no API keys are needed and nothing secret is
committed. Every model id can be overridden with an environment variable, e.g. point
HARD_MODEL at a hosted model (HARD_MODEL=gpt-4o-mini + OPENAI_API_KEY in the environment).

Setup:
    pip install -r requirements.txt
    ollama pull llama3.2:1b && ollama pull llama3.1:8b && ollama pull llama3.2:3b
Run:
    python gateway_app.py          # two demo calls
    python measure.py              # 10 inputs per task -> results/
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import litellm

EASY_MODEL = os.environ.get("EASY_MODEL", "ollama/llama3.2:1b")  # cheap/fast
HARD_MODEL = os.environ.get("HARD_MODEL", "ollama/llama3.1:8b")  # stronger
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", "ollama/llama3.2:3b")  # if the primary fails

# Per-task request settings. The hard task gets a longer timeout and more output tokens.
TIMEOUTS = {"easy": float(os.environ.get("EASY_TIMEOUT", 30)), "hard": float(os.environ.get("HARD_TIMEOUT", 120))}
MAX_TOKENS = {"easy": 5, "hard": 300}

litellm.drop_params = True  # ignore params a provider does not support instead of failing
litellm.suppress_debug_info = True


class GatewayError(RuntimeError):
    """Raised when the primary AND the fallback model both fail."""


@dataclass
class CallResult:
    """What the gateway returns: the text plus everything needed to measure the call."""

    text: str
    task: str
    model: str  # the model that actually answered
    primary: str  # the model routing picked
    fell_back: bool
    latency_s: float
    prompt_tokens: int
    completion_tokens: int
    errors: list[str] = field(default_factory=list)


def _complete(model: str, prompt: str, timeout: float, max_tokens: int):
    return litellm.completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        timeout=timeout,
        max_tokens=max_tokens,
        temperature=0,
    )


def call_model(model: str, prompt: str, task: str = "easy", *, _attempt: int = 0) -> CallResult:
    """Single choke point for all model calls — route, log, and fall back here.

    On any exception (provider error, unknown model, timeout) the call is retried ONCE on
    FALLBACK_MODEL. The `_attempt` counter is the loop guard: a failing fallback raises
    GatewayError instead of falling back again, and if the primary already IS the fallback
    model there is nothing different to try, so it raises straight away.
    """
    timeout, max_tokens = TIMEOUTS[task], MAX_TOKENS[task]
    started = time.perf_counter()
    try:
        resp = _complete(model, prompt, timeout, max_tokens)
    except Exception as exc:  # noqa: BLE001 - any provider failure triggers the fallback
        error = f"{model}: {type(exc).__name__}: {str(exc)[:160]}"
        if _attempt >= 1 or model == FALLBACK_MODEL:
            raise GatewayError(error) from exc
        print(f"[gateway] {error} -> falling back to {FALLBACK_MODEL}")
        result = call_model(FALLBACK_MODEL, prompt, task, _attempt=_attempt + 1)
        result.primary, result.fell_back = model, True
        result.errors.insert(0, error)
        result.latency_s = time.perf_counter() - started  # include the failed attempt
        return result

    usage = resp.get("usage") or {}
    return CallResult(
        text=resp["choices"][0]["message"]["content"].strip(),
        task=task,
        model=model,
        primary=model,
        fell_back=False,
        latency_s=time.perf_counter() - started,
        prompt_tokens=int(usage.get("prompt_tokens") or 0),
        completion_tokens=int(usage.get("completion_tokens") or 0),
    )


def pick_model(task: str) -> str:
    """Task-aware routing rule: easy work goes to the cheap model, hard work to the strong one."""
    if task == "easy":
        return EASY_MODEL
    if task == "hard":
        return HARD_MODEL
    raise ValueError(f"unknown task {task!r} (expected 'easy' or 'hard')")


def route(task: str, prompt: str) -> CallResult:
    model = pick_model(task)
    result = call_model(model, prompt, task)
    note = f" (fallback from {result.primary})" if result.fell_back else ""
    print(f"[{task}] model={result.model}{note} latency={result.latency_s:.2f}s")
    return result


# --- The two tasks -----------------------------------------------------------------
def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", f"Reply with one word (positive/negative/neutral): {review}").text


def explain_bug(code: str) -> str:  # HARD
    return route("hard", f"Explain the bug in this code and suggest a fix:\n{code}").text


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
