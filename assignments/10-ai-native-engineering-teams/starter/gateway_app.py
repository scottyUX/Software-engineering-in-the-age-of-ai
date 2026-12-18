"""AI-Native Teams — gateway + routing for Week 10.

Two LLM tasks of different difficulty, both routed through ONE gateway function so
models can be swapped or re-routed in one place.

Uses LiteLLM (https://docs.litellm.ai) as an OpenAI-compatible gateway across providers.
By default all three models are local Ollama models (cost $0). Override any of them with
env vars, for example a hosted strong model:

    export HARD_MODEL=gpt-4o-mini OPENAI_API_KEY=...   # key from env, never committed

Setup:
    pip install -r requirements.txt
    ollama pull llama3.2:1b && ollama pull llama3.1:8b && ollama pull qwen2.5:1.5b
Run:
    python gateway_app.py      # two demo calls
    python measure.py          # 10 inputs per task, latency + cost table
"""
import os
import time

import litellm

# Routing config: model ids use LiteLLM prefixes ("ollama/..." = local Ollama).
EASY_MODEL = os.getenv("EASY_MODEL", "ollama/llama3.2:1b")          # small, fast
HARD_MODEL = os.getenv("HARD_MODEL", "ollama/llama3.1:8b")          # stronger
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "ollama/qwen2.5:1.5b")  # different family
TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "120"))

# Rules: which model a task type goes to. Unknown tasks go to the strong model, because
# misrouting a hard task to a weak model costs more than overpaying for an easy one.
ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}

litellm.suppress_debug_info = True


class GatewayError(RuntimeError):
    """Raised when the primary and the fallback model both fail."""


def _complete(model: str, prompt: str):
    return litellm.completion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        timeout=TIMEOUT_S,
        temperature=0,
    )


def call_model(model: str, prompt: str, *, _is_fallback: bool = False) -> dict:
    """Single choke point for all model calls: call, log, and fall back here.

    Returns a dict with the text, the model that actually answered, token counts,
    cost in USD and latency, so callers and the measurement script see the same data.
    Fallback happens at most once: a failing fallback raises instead of retrying, and a
    primary that *is* the fallback model is not retried on itself.
    """
    started = time.perf_counter()
    try:
        resp = _complete(model, prompt)
    except Exception as exc:  # noqa: BLE001 - any provider error/timeout triggers fallback
        if _is_fallback or model == FALLBACK_MODEL:
            raise GatewayError(f"{model} failed and no fallback is left: {exc}") from exc
        print(f"  ! {model} failed ({type(exc).__name__}); falling back to {FALLBACK_MODEL}")
        result = call_model(FALLBACK_MODEL, prompt, _is_fallback=True)
        result["fell_back_from"] = model
        result["latency_s"] = time.perf_counter() - started  # includes the failed attempt
        return result

    usage = getattr(resp, "usage", None)
    prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
    completion_tokens = getattr(usage, "completion_tokens", 0) or 0
    try:
        cost = litellm.completion_cost(completion_response=resp)
    except Exception:  # noqa: BLE001 - model missing from LiteLLM's price map
        cost = 0.0
    if model.startswith("ollama/"):
        cost = 0.0  # local inference: no per-token bill
    return {
        "text": resp["choices"][0]["message"]["content"].strip(),
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "cost_usd": cost,
        "latency_s": time.perf_counter() - started,
        "fell_back_from": None,
    }


def pick_model(task: str) -> str:
    return ROUTES.get(task, HARD_MODEL)


def route(task: str, prompt: str) -> dict:
    """Pick EASY_MODEL for the easy task and HARD_MODEL for the hard task."""
    model = pick_model(task)
    result = call_model(model, prompt)
    note = f" (fallback from {result['fell_back_from']})" if result["fell_back_from"] else ""
    print(f"[{task}] model={result['model']}{note} latency={result['latency_s']:.2f}s "
          f"cost=${result['cost_usd']:.6f}")
    return result


# --- The two tasks -----------------------------------------------------------------
SENTIMENT_PROMPT = "Reply with one word (positive/negative/neutral): {review}"
BUG_PROMPT = "Explain the bug in this code and suggest a fix:\n{code}"


def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", SENTIMENT_PROMPT.format(review=review))["text"]


def explain_bug(code: str) -> str:  # HARD
    return route("hard", BUG_PROMPT.format(code=code))["text"]


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
