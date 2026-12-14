"""Week 10: Task-aware LLM routing through LiteLLM."""

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import litellm
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

litellm.suppress_debug_info = True

EASY_MODEL = os.getenv("EASY_MODEL", "ollama/qwen3:4b")
HARD_MODEL = os.getenv("HARD_MODEL", "gemini/gemini-3.8-flash")
FALLBACK_MODEL = os.getenv(
    "FALLBACK_MODEL", "ollama/llama3.1:8b"
)

TIMEOUT = float(os.getenv("MODEL_TIMEOUT", "120"))
OLLAMA_URL = os.getenv(
    "OLLAMA_URL", "http://localhost:11434"
)


@dataclass
class ModelResult:
    requested_model: str
    actual_model: str
    content: str
    latency_seconds: float
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    fallback_used: bool
    attempts: int
    primary_error: str | None
    reasoning_tokens: int | None = None
    finish_reason: str | None = None


class GatewayError(RuntimeError):
    """Raised when all permitted model attempts fail."""


def call_model(
    model: str,
    prompt: str,
    *,
    return_metrics: bool = False,
    allow_fallback: bool = True,
    task: str = "hard",
) -> str | ModelResult:
    """Single gateway for generation, fallback and metrics."""

    started = time.perf_counter()
    candidates = [model]

    if allow_fallback and FALLBACK_MODEL != model:
        candidates.append(FALLBACK_MODEL)

    primary_error = None

    for attempt, candidate in enumerate(candidates, start=1):
        try:
            options = {
                "timeout": TIMEOUT,
                "num_retries": 0,
            }

            if candidate.startswith("ollama/"):
                options.update({
                    "api_base": OLLAMA_URL,
                    "temperature": 0,
                    "max_tokens": (
                        512 if candidate.startswith("ollama/qwen3")
                        else 64 if task == "easy"
                        else 1024
                    ),
                })

            candidate_prompt = prompt

            response = litellm.completion(
                model=candidate,
                messages=[
                    {
                        "role": "user",
                        "content": candidate_prompt,
                    }
                ],
                **options,
            )

            content = (
                response.choices[0].message.content or ""
            ).strip()

            if not content:
                raise ValueError("Empty model response")

            usage = getattr(response, "usage", None)

            result = ModelResult(
                requested_model=model,
                actual_model=candidate,
                content=content,
                latency_seconds=round(
                    time.perf_counter() - started, 4
                ),
                prompt_tokens=getattr(
                    usage, "prompt_tokens", None
                ),
                completion_tokens=getattr(
                    usage, "completion_tokens", None
                ),
                total_tokens=getattr(
                    usage, "total_tokens", None
                ),
                fallback_used=attempt > 1,
                attempts=attempt,
                primary_error=primary_error,
                reasoning_tokens=getattr(
                    getattr(usage, 'completion_tokens_details', None),
                    'reasoning_tokens', None
                ),
                finish_reason=getattr(response.choices[0], 'finish_reason', None),
            )

            return result if return_metrics else result.content

        except Exception as exc:
            error_type = type(exc).__name__

            if attempt == 1:
                primary_error = error_type

            if attempt == len(candidates):
                raise GatewayError(
                    f"Gateway failed after {attempt} attempt(s); "
                    f"last error: {error_type}"
                ) from None


def route(
    task: str,
    prompt: str,
    *,
    return_metrics: bool = False,
) -> str | ModelResult:
    """Select the primary model according to task difficulty."""

    models = {
        "easy": EASY_MODEL,
        "hard": HARD_MODEL,
    }

    if task not in models:
        raise ValueError(f"Unknown task: {task}")

    result = call_model(
        models[task],
        prompt,
        return_metrics=True,
        task=task,
    )

    if return_metrics:
        return result

    print(
        f"[{task}] model={result.actual_model} "
        f"latency={result.latency_seconds:.2f}s "
        f"fallback={result.fallback_used}"
    )

    return result.content


def sentiment_prompt(review: str) -> str:
    return (
        "Classify the sentiment of the review below. "
        "Return exactly one lowercase label: "
        "positive, negative, or neutral. "
        "Do not explain your answer.\n"
        f"Review: {review}\n"
        "Label:"
    )


def bug_prompt(code: str) -> str:
    return (
        "Explain the bug in the following Python code. "
        "Identify the root cause, describe its consequence, "
        "and suggest a concrete correct fix. "
        "Use at most 150 words. Be technically precise.\n"
        f"{code}"
    )


def classify_sentiment(review: str) -> str:
    return route("easy", sentiment_prompt(review))


def explain_bug(code: str) -> str:
    return route("hard", bug_prompt(code))


if __name__ == "__main__":
    examples = [
        (
            "easy",
            sentiment_prompt(
                "This product totally changed my morning routine!"
            ),
        ),
        (
            "hard",
            bug_prompt(
                "def avg(xs): return sum(xs) / len(xs)"
            ),
        ),
    ]

    for task, prompt in examples:
        result = route(task, prompt, return_metrics=True)
        print(json.dumps(asdict(result), indent=2))
