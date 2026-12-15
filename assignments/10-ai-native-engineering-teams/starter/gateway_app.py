"""AI-Native Teams — gateway + routing for Week 10.

Two LLM tasks of different difficulty, both routed through ONE gateway function
(`call_model`) so models are swapped/routed/logged in one place. LiteLLM is the gateway.

Setup:
    pip install -r requirements.txt
    ollama pull llama3.1:8b          # easy model, local => $0
    export GROQ_API_KEY=...          # hard + fallback models (never commit it)
Run:
    python gateway_app.py            # two demo calls
    python bench.py                  # 10 inputs per task -> results.md
"""
import os
import time

import litellm

litellm.suppress_debug_info = True

# Models are env-overridable so the policy can change without a code change.
EASY_MODEL = os.getenv("EASY_MODEL", "ollama/llama3.1:8b")            # local, $0
HARD_MODEL = os.getenv("HARD_MODEL", "groq/openai/gpt-oss-120b")      # strong, hosted
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "groq/openai/gpt-oss-20b")  # different provider than EASY
TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "60"))

# USD per 1M tokens (input, output). Groq public pricing; local Ollama = 0.
# ponytail: hand-kept table, switch to litellm.completion_cost once it knows these ids.
PRICES = {
    "groq/openai/gpt-oss-120b": (0.15, 0.60),
    "groq/openai/gpt-oss-20b": (0.075, 0.30),
}

ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}

# Every call appends one record here: the "observability" of the gateway.
CALL_LOG: list[dict] = []


def cost_usd(model: str, usage) -> float:
    if model.startswith("ollama/"):
        return 0.0
    p_in, p_out = PRICES.get(model, (0.0, 0.0))
    return (usage.prompt_tokens * p_in + usage.completion_tokens * p_out) / 1_000_000


def call_model(model: str, prompt: str, _is_fallback: bool = False) -> str:
    """Single choke point for all model calls — log, price, and fall back here."""
    started = time.time()
    try:
        resp = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            timeout=TIMEOUT_S,
            num_retries=0,
        )
    except Exception as exc:  # noqa: BLE001
        CALL_LOG.append({"model": model, "ok": False, "error": type(exc).__name__,
                         "latency": time.time() - started, "cost": 0.0})
        # Loop guard: fall back exactly once, and never "fall back" to the same model.
        if _is_fallback or model == FALLBACK_MODEL:
            raise
        print(f"  ! {model} failed ({type(exc).__name__}); falling back to {FALLBACK_MODEL}")
        return call_model(FALLBACK_MODEL, prompt, _is_fallback=True)
    CALL_LOG.append({"model": model, "ok": True, "fallback": _is_fallback,
                     "latency": time.time() - started, "cost": cost_usd(model, resp.usage),
                     "tokens": resp.usage.total_tokens})
    return (resp["choices"][0]["message"]["content"] or "").strip()


def route(task: str, prompt: str) -> str:
    """Task-aware routing: easy -> cheap local model, hard -> strong hosted model."""
    if task not in ROUTES:
        raise ValueError(f"unknown task {task!r}")
    model = ROUTES[task]
    started = time.time()
    out = call_model(model, prompt)
    print(f"[{task}] model={CALL_LOG[-1]['model']} latency={time.time() - started:.2f}s")
    return out


# --- The two tasks -----------------------------------------------------------------
def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", f"Reply with one word (positive/negative/neutral): {review}")


def explain_bug(code: str) -> str:  # HARD
    return route("hard", f"Explain the bug in this code and suggest a fix:\n{code}")


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
