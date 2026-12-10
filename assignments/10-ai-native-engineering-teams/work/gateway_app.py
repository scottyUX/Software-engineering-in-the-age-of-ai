"""AI-Native Teams — gateway + routing for Week 10.

Two LLM tasks of different difficulty, both routed through ONE gateway function
(`call_model`) via LiteLLM, so routing, logging, fallback and cost tracking live in one
place.

Models are configured with environment variables (defaults run fully local on Ollama):

    EASY_MODEL      cheap/fast model for the easy task   (default ollama/llama3.2:1b)
    HARD_MODEL      stronger model for the hard task     (default ollama/llama3.1:8b)
    FALLBACK_MODEL  used once if the primary fails       (default ollama/llama3.2:1b)
    MODEL_TIMEOUT   seconds before a call counts as failed (default 60)

To route the hard task to a hosted model, set e.g. HARD_MODEL=gpt-4o-mini and the
provider key (OPENAI_API_KEY) in your shell or a git-ignored .env file. Keys are never
read from or written to the repo.

Run:
    pip install -r requirements.txt
    python gateway_app.py
"""

import os
import time
from dataclasses import dataclass

import litellm

EASY_MODEL = os.environ.get("EASY_MODEL", "ollama/llama3.2:1b")
HARD_MODEL = os.environ.get("HARD_MODEL", "ollama/llama3.1:8b")
FALLBACK_MODEL = os.environ.get("FALLBACK_MODEL", "ollama/llama3.2:1b")
MODEL_TIMEOUT = float(os.environ.get("MODEL_TIMEOUT", "60"))

ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}


@dataclass
class CallResult:
    text: str
    model: str  # the model that actually answered
    latency_s: float
    cost_usd: float
    prompt_tokens: int
    completion_tokens: int
    fell_back: bool = False
    error: str | None = None  # primary error, if we fell back


def _complete(model: str, prompt: str) -> CallResult:
    started = time.perf_counter()
    resp = litellm.completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        timeout=MODEL_TIMEOUT,
        temperature=0,
    )
    latency = time.perf_counter() - started
    try:
        cost = float(litellm.completion_cost(completion_response=resp) or 0.0)
    except Exception:  # noqa: BLE001 - unknown/local models have no price: count as $0
        cost = 0.0
    usage = resp.get("usage") or {}
    return CallResult(
        text=resp["choices"][0]["message"]["content"].strip(),
        model=model,
        latency_s=latency,
        cost_usd=cost,
        prompt_tokens=int(usage.get("prompt_tokens") or 0),
        completion_tokens=int(usage.get("completion_tokens") or 0),
    )


def call_model(model: str, prompt: str, *, allow_fallback: bool = True) -> CallResult:
    """Single choke point for all model calls.

    On any error or timeout from the primary model, retry ONCE on FALLBACK_MODEL. The
    fallback call is made with allow_fallback=False, and we never "fall back" to the
    model that just failed, so there is no way to loop.
    """
    try:
        return _complete(model, prompt)
    except Exception as exc:
        if not allow_fallback or model == FALLBACK_MODEL:
            raise
        print(f"  ! {model} failed ({type(exc).__name__}: {exc}); falling back to {FALLBACK_MODEL}")
        result = call_model(FALLBACK_MODEL, prompt, allow_fallback=False)
        result.fell_back = True
        result.error = f"{type(exc).__name__}: {exc}"
        return result


def route(task: str, prompt: str) -> CallResult:
    """Pick the model by task difficulty: easy -> EASY_MODEL, hard -> HARD_MODEL."""
    try:
        model = ROUTES[task]
    except KeyError:
        raise ValueError(f"unknown task {task!r}; expected one of {sorted(ROUTES)}") from None
    result = call_model(model, prompt)
    print(
        f"[{task}] model={result.model} latency={result.latency_s:.2f}s "
        f"cost=${result.cost_usd:.6f}{' (fallback)' if result.fell_back else ''}"
    )
    return result


# --- The two tasks -----------------------------------------------------------------
def classify_sentiment(review: str) -> CallResult:  # EASY
    return route("easy", f"Reply with one word (positive/negative/neutral): {review}")


def explain_bug(code: str) -> CallResult:  # HARD
    return route("hard", f"Explain the bug in this code and suggest a fix:\n{code}")


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!").text)
    print(explain_bug("def avg(xs): return sum(xs) / len(xs) # crashes on []").text)
