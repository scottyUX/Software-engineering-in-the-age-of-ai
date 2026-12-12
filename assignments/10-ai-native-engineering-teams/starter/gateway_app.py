"""AI-Native Teams — gateway + routing for Week 10.

Two LLM tasks of different difficulty, both routed through ONE gateway function so you
can swap/route models in one place.

Uses LiteLLM (https://docs.litellm.ai) as an OpenAI-compatible gateway across providers.
Defaults to local Ollama models (zero cost, no API keys required), and can be
overridden via EASY_MODEL, HARD_MODEL, and FALLBACK_MODEL environment variables.

Setup:
    pip install -r requirements.txt
Run:
    python gateway_app.py
"""

import os
import time

import litellm

EASY_MODEL = os.getenv("EASY_MODEL", "ollama/gemma3:4b")  # small/fast/cheap
HARD_MODEL = os.getenv("HARD_MODEL", "ollama/llama3.1:8b")  # stronger
FALLBACK_MODEL = os.getenv(
    "FALLBACK_MODEL", "ollama/mistral:7b"
)  # used if primary errors

TASK_ROUTES = {
    "easy": EASY_MODEL,
    "hard": HARD_MODEL,
}


def call_model(model: str, prompt: str, *, _allow_fallback: bool = True) -> str:
    """Single choke point for all model calls — route, log, and fall back here."""
    try:
        resp = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            timeout=60,
        )
        return resp["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        if _allow_fallback and FALLBACK_MODEL and model != FALLBACK_MODEL:
            print(
                f"[fallback] primary={model} failed ({exc}); retrying with {FALLBACK_MODEL}"
            )
            return call_model(FALLBACK_MODEL, prompt, _allow_fallback=False)
        raise


def route(task: str, prompt: str) -> str:
    """Pick EASY_MODEL for 'easy' and HARD_MODEL for 'hard', then call through the gateway."""
    if task not in TASK_ROUTES:
        raise ValueError(f"Unknown task {task!r}; expected one of {list(TASK_ROUTES)}")
    model = TASK_ROUTES[task]
    started = time.perf_counter()
    out = call_model(model, prompt)
    print(f"[{task}] model={model} latency={time.perf_counter() - started:.2f}s")
    return out


# --- The two tasks -----------------------------------------------------------------
def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", f"Reply with one word (positive/negative/neutral): {review}")


def explain_bug(code: str) -> str:  # HARD
    return route("hard", f"Explain the bug in this code and suggest a fix:\n{code}")


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
