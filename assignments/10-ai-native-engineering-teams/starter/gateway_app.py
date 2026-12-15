"""AI-Native Teams — gateway + routing for Week 10.

Two LLM tasks of different difficulty, both routed through ONE gateway function so you
can swap/route models in one place.

Uses LiteLLM (https://docs.litellm.ai) as an OpenAI-compatible gateway across providers.
Default configuration is fully local (Ollama), so no API key is needed and API cost is $0:

    EASY_MODEL     = ollama/llama3.2:3b   (small / cheap, ~3.2B params)
    HARD_MODEL     = ollama/llama3.1:8b   (stronger, ~8B params)
    FALLBACK_MODEL = ollama/mistral:latest (different model family, ~7B params)

Every value can be overridden with an environment variable of the same name, e.g. to
use a hosted model for the hard task:

    export HARD_MODEL=gpt-4o-mini
    export OPENAI_API_KEY=...        # read by LiteLLM from the environment, never stored here

Setup:
    pip install -r requirements.txt
Run:
    python gateway_app.py
"""
from __future__ import annotations

import os
import re
import sys
import time
from dataclasses import dataclass, field

import litellm

litellm.suppress_debug_info = True  # keep provider error banners out of logs


def _env(name: str, default: str) -> str:
    value = os.getenv(name, "").strip()
    return value or default


# --- Gateway configuration (env-overridable; no secrets live in this file) ----------
EASY_MODEL = _env("EASY_MODEL", "ollama/llama3.2:3b")         # cheap/fast
HARD_MODEL = _env("HARD_MODEL", "ollama/llama3.1:8b")         # stronger
FALLBACK_MODEL = _env("FALLBACK_MODEL", "ollama/mistral:latest")  # used if the primary errors
TIMEOUT_S = float(_env("GATEWAY_TIMEOUT_S", "180"))           # per-attempt timeout (primary)
FALLBACK_TIMEOUT_S = float(_env("GATEWAY_FALLBACK_TIMEOUT_S", "180"))
TEMPERATURE = float(_env("GATEWAY_TEMPERATURE", "0"))         # 0 = more reproducible runs

# Routing rules: task name -> tier. Aliases let callers use descriptive task names.
TASK_TIERS = {
    "easy": "easy",
    "sentiment": "easy",
    "hard": "hard",
    "bug-explanation": "hard",
}
POLICIES = ("task_aware", "always_strong")

# Optional explicit USD prices per 1M tokens for hosted models: {"model": (input, output)}.
# Leave empty to fall back to LiteLLM's bundled price map. Local models are always $0.
PRICE_PER_MTOK: dict[str, tuple[float, float]] = {}

LOCAL_PREFIXES = ("ollama/", "ollama_chat/")


class GatewayError(RuntimeError):
    """Raised when the primary model and the fallback model both fail."""

    def __init__(self, message: str, attempts: list[dict]):
        super().__init__(message)
        self.attempts = attempts


@dataclass
class GatewayResult:
    text: str
    requested_model: str            # primary model the router picked
    model_used: str                 # model that actually produced `text`
    fallback_used: bool
    latency_s: float                # wall-clock across all attempts (monotonic clock)
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: float | None
    cost_source: str
    attempts: list[dict] = field(default_factory=list)


# --- Helpers -----------------------------------------------------------------------
_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-]{8,}"),
    re.compile(r"(?i)((?:api[_-]?key|token|secret|authorization)\s*[=:]\s*)['\"]?[^\s'\",]+"),
]


def redact(text: str, limit: int = 200) -> str:
    """Strip anything that looks like a credential and cap the length of error text."""
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub(lambda m: (m.group(1) if m.groups() else "") + "[REDACTED]", text)
    for name, value in os.environ.items():
        if value and len(value) >= 8 and any(k in name.upper() for k in ("KEY", "TOKEN", "SECRET")):
            text = text.replace(value, "[REDACTED]")
    return text[:limit]


def is_local_model(model: str) -> bool:
    return model.startswith(LOCAL_PREFIXES)


def is_timeout(exc: BaseException) -> bool:
    return isinstance(exc, (litellm.Timeout, TimeoutError)) or "timeout" in type(exc).__name__.lower()


def compute_cost_usd(model: str, input_tokens: int | None,
                     output_tokens: int | None) -> tuple[float | None, str]:
    """API cost of one request. Local models have no API fee (hardware/electricity excluded)."""
    if is_local_model(model):
        return 0.0, "local (no API fee)"
    if input_tokens is None or output_tokens is None:
        return None, "unknown (provider returned no token usage)"
    if model in PRICE_PER_MTOK:
        in_price, out_price = PRICE_PER_MTOK[model]
        return (input_tokens * in_price + output_tokens * out_price) / 1_000_000, "PRICE_PER_MTOK"
    try:
        in_cost, out_cost = litellm.cost_per_token(
            model=model, prompt_tokens=input_tokens, completion_tokens=output_tokens)
        return in_cost + out_cost, "litellm price map"
    except Exception:  # noqa: BLE001 - unknown model in the price map
        return None, "unknown (no price for model)"


def _usage(resp) -> tuple[int | None, int | None]:
    usage = getattr(resp, "usage", None) or (resp.get("usage") if isinstance(resp, dict) else None)
    if usage is None:
        return None, None
    get = usage.get if isinstance(usage, dict) else lambda k: getattr(usage, k, None)
    return get("prompt_tokens"), get("completion_tokens")


# --- The single choke point -------------------------------------------------------
def call_model(model: str, prompt: str, *, timeout: float | None = None,
               fallback_model: str | None = None,
               fallback_timeout: float | None = None) -> GatewayResult:
    """Single choke point for all model calls — route, log, and fall back here.

    At most two attempts: the primary model, then FALLBACK_MODEL once. No recursion and
    no LiteLLM-internal retries, so a failure can never loop. If the fallback equals the
    primary it is skipped (retrying the same broken model is not a fallback).
    """
    fallback = FALLBACK_MODEL if fallback_model is None else fallback_model
    plan = [(model, TIMEOUT_S if timeout is None else timeout)]
    if fallback and fallback != model:
        plan.append((fallback, FALLBACK_TIMEOUT_S if fallback_timeout is None else fallback_timeout))

    attempts: list[dict] = []
    started = time.perf_counter()
    for index, (candidate, limit) in enumerate(plan):
        attempt_started = time.perf_counter()
        try:
            resp = litellm.completion(
                model=candidate,
                messages=[{"role": "user", "content": prompt}],
                timeout=limit,
                temperature=TEMPERATURE,
                num_retries=0,
            )
            text = (resp["choices"][0]["message"]["content"] or "").strip()
        except Exception as exc:  # noqa: BLE001 - any provider error triggers the fallback
            attempts.append({
                "model": candidate,
                "ok": False,
                "error_type": "timeout" if is_timeout(exc) else type(exc).__name__,
                "error": redact(str(exc)),
                "latency_s": round(time.perf_counter() - attempt_started, 4),
            })
            continue
        attempts.append({"model": candidate, "ok": True,
                         "latency_s": round(time.perf_counter() - attempt_started, 4)})
        input_tokens, output_tokens = _usage(resp)
        cost, source = compute_cost_usd(candidate, input_tokens, output_tokens)
        return GatewayResult(
            text=text, requested_model=model, model_used=candidate, fallback_used=index > 0,
            latency_s=time.perf_counter() - started, input_tokens=input_tokens,
            output_tokens=output_tokens, cost_usd=cost, cost_source=source, attempts=attempts)

    tried = ", ".join(f"{a['model']} ({a['error_type']})" for a in attempts)
    raise GatewayError(f"All models failed: {tried}", attempts)


def select_model(task: str, policy: str = "task_aware") -> str:
    """Routing rule: easy task -> EASY_MODEL, hard task -> HARD_MODEL."""
    if policy not in POLICIES:
        raise ValueError(f"Unsupported policy {policy!r}; expected one of {POLICIES}")
    tier = TASK_TIERS.get(task)
    if tier is None:
        raise ValueError(f"Unsupported task {task!r}; expected one of {sorted(TASK_TIERS)}")
    if policy == "always_strong" or tier == "hard":
        return HARD_MODEL
    return EASY_MODEL


def route(task: str, prompt: str, *, policy: str = "task_aware",
          verbose: bool = True) -> GatewayResult:
    """Pick EASY_MODEL for the easy task and HARD_MODEL for the hard task, then call it."""
    model = select_model(task, policy)
    result = call_model(model, prompt)
    if verbose:
        cost = "n/a" if result.cost_usd is None else f"${result.cost_usd:.6f}"
        print(f"[{task}] model={result.model_used} requested={model} "
              f"fallback={result.fallback_used} latency={result.latency_s:.2f}s "
              f"tokens={result.input_tokens}/{result.output_tokens} cost={cost}",
              file=sys.stderr)
    return result


# --- The two tasks -----------------------------------------------------------------
PROMPT_VARIANTS = {
    # Original starter prompt (used for the v1 benchmark).
    "v1_starter": "Reply with one word (positive/negative/neutral): {review}",
    # Defines each label and pins the output format; no examples from the benchmark.
    "v2_defined": (
        "Classify the sentiment of the text below as positive, negative, or neutral.\n"
        "- positive: the writer expresses satisfaction, praise or another favourable opinion.\n"
        "- negative: the writer expresses dissatisfaction, a complaint or another unfavourable opinion.\n"
        "- neutral: the text only states facts or information and expresses no opinion.\n"
        "Answer with exactly one lowercase word: positive, negative, or neutral.\n\n"
        "Text: {review}"
    ),
}
SENTIMENT_PROMPT_VERSION = _env("SENTIMENT_PROMPT_VERSION", "v1_starter")
SENTIMENT_PROMPT = PROMPT_VARIANTS[SENTIMENT_PROMPT_VERSION]
BUG_PROMPT = "Explain the bug in this code and suggest a fix:\n{code}"


def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", SENTIMENT_PROMPT.format(review=review)).text


def explain_bug(code: str) -> str:  # HARD
    return route("hard", BUG_PROMPT.format(code=code)).text


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
