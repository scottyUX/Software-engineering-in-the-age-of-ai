"""AI-Native Teams — gateway + routing implementation for Week 10."""
import os
import time
import litellm

EASY_MODEL = "groq/openai/gpt-oss-20b"       # fast/cheap route
HARD_MODEL = "groq/openai/gpt-oss-120b"      # stronger reasoning route
FALLBACK_MODEL = "groq/openai/gpt-oss-20b"   # fallback if primary errors/times out

PRICING_PER_1M = {
    "groq/openai/gpt-oss-20b": (0.17, 0.36),
    "groq/openai/gpt-oss-120b": (0.33, 0.71),
}


def estimate_cost(resp, model: str) -> float:
    try:
        cost = litellm.completion_cost(completion_response=resp)
        if cost and cost > 0:
            return float(cost)
    except Exception:  # noqa: BLE001
        pass
    usage = getattr(resp, "usage", None) or {}
    in_tok = getattr(usage, "prompt_tokens", 0) or usage.get("prompt_tokens", 0)
    out_tok = getattr(usage, "completion_tokens", 0) or usage.get("completion_tokens", 0)
    in_rate, out_rate = PRICING_PER_1M.get(model, (0.17, 0.36))
    return (in_tok * in_rate + out_tok * out_rate) / 1_000_000


def call_model(model: str, prompt: str, _is_fallback: bool = False) -> tuple[str, str, float]:
    """Single choke point for all model calls — route, log, and fall back here."""
    try:
        resp = litellm.completion(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            timeout=30,
        )
        content = resp["choices"][0]["message"]["content"].strip()
        cost = estimate_cost(resp, model)
        return content, model, cost
    except Exception as exc:  # noqa: BLE001
        if _is_fallback or model == FALLBACK_MODEL:
            raise
        print(f"  [fallback] primary={model} failed ({type(exc).__name__}); retrying with {FALLBACK_MODEL}")
        return call_model(FALLBACK_MODEL, prompt, _is_fallback=True)


def route(task: str, prompt: str) -> dict:
    """Route easy tasks to EASY_MODEL and hard tasks to HARD_MODEL."""
    if task == "easy":
        target_model = EASY_MODEL
    elif task == "hard":
        target_model = HARD_MODEL
    else:
        raise ValueError(f"Unknown task type: {task}")

    started = time.time()
    out, used_model, cost = call_model(target_model, prompt)
    latency = time.time() - started
    print(f"[{task}] target={target_model} used={used_model} latency={latency:.2f}s cost=${cost:.6f}")
    return {"task": task, "model": used_model, "latency": latency, "cost": cost, "output": out}


def classify_sentiment(review: str) -> dict:  # EASY
    return route("easy", f"Reply with one word (positive/negative/neutral): {review}")


def explain_bug(code: str) -> dict:  # HARD
    return route("hard", f"Explain the bug in this code concisely and suggest a fix:\n{code}")


SENTIMENT_INPUTS = [
    "This product totally changed my morning routine!",
    "Arrived broken and customer support never replied.",
    "It works as expected, nothing special.",
    "Best purchase I made all year—worth every penny.",
    "Battery died after two days of normal use.",
    "The packaging was fine and delivery was on schedule.",
    "Super intuitive interface and blazing fast performance.",
    "Way too expensive for such flimsy build quality.",
    "Standard size, fits the desk without issues.",
    "Exceeded all my expectations; I already bought a second one.",
]

BUG_INPUTS = [
    "def avg(xs): return sum(xs) / len(xs)  # crashes on []",
    "def append_item(x, items=[]): items.append(x); return items",
    "for i in range(len(nums)): if nums[i] % 2 == 0: nums.pop(i)",
    "if user.role == 'admin' or 'moderator': allow_access()",
    "def is_even(n): return n % 2 == 1",
    "data = json.loads(file_path)  # passing path string instead of file content",
    "while count < 10: print(count)  # forgot increment",
    "def divide(a, b): try: return a / b except: pass",
    "users = {'alice': 1}; print(users['bob'])",
    "def greet(name): print('Hello ' + name)  # called with None",
]


def verify_fallback() -> None:
    """Demonstrate fallback behavior when primary model fails."""
    print("\n--- Fallback Check (simulated invalid primary model) ---")
    started = time.time()
    out, used_model, cost = call_model("groq/non-existent-model-id", "Reply with one word: ok")
    print(f"[fallback-test] used={used_model} latency={time.time() - started:.2f}s cost=${cost:.6f} out={out}")


if __name__ == "__main__":
    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("Set GROQ_API_KEY in your environment before running.")

    results = []
    print("--- Running 10 EASY (sentiment) requests ---")
    for text in SENTIMENT_INPUTS:
        results.append(classify_sentiment(text))
        time.sleep(0.5)

    print("\n--- Running 10 HARD (bug-explanation) requests ---")
    for snippet in BUG_INPUTS:
        results.append(explain_bug(snippet))
        time.sleep(0.5)

    verify_fallback()

    print("\n--- Summary by Route ---")
    for task_name in ("easy", "hard"):
        subset = [r for r in results if r["task"] == task_name]
        avg_lat = sum(r["latency"] for r in subset) / len(subset)
        avg_cost = sum(r["cost"] for r in subset) / len(subset)
        tot_cost = sum(r["cost"] for r in subset)
        print(
            f"Route={task_name:<4} | n={len(subset)} | avg_latency={avg_lat:.2f}s | "
            f"avg_cost=${avg_cost:.6f} | total_cost=${tot_cost:.6f}"
        )
