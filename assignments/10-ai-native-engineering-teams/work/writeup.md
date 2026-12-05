# Week 10 Writeup: AI-Native Teams, Gateway, Routing & Cost

**Name:** Parwana Babakarkhil
**Gateway:** LiteLLM 1.112.2 (Python 3.12), every call goes through `call_model()` in [`starter/gateway_app.py`](starter/gateway_app.py)
**Models:** all local through Ollama on my laptop (Windows, CPU), so no API keys are used and none can be committed
**Raw data:** [`results/`](results/): `runs.csv` (every call), `summary.json`, `easy-models.csv`

---

## 1. Routing + fallback config

| Setting | Value | Why |
|---|---|---|
| `EASY_MODEL` | `ollama/llama3.2:1b` | smallest, fastest model for one-word sentiment |
| `HARD_MODEL` | `ollama/llama3.1:8b` | strongest model I can run locally, for bug explanations |
| `FALLBACK_MODEL` | `ollama/llama3.2:3b` | a different model, so a broken primary has an alternative |
| Timeout | easy 30 s, hard 120 s | the hard task produces ~250 tokens on CPU |
| `max_tokens` | easy 5, hard 300 | the easy answer is one word, so cap the output |
| Keys | none; every model id can be overridden with an env var (`HARD_MODEL=gpt-4o-mini` + `OPENAI_API_KEY`) | nothing secret in the repo |

**Rules.** `pick_model(task)` returns `EASY_MODEL` for `easy` and `HARD_MODEL` for `hard`, and
rejects any other task name. `call_model()` catches *any* provider exception (unknown model,
timeout, server error) and retries **once** on `FALLBACK_MODEL`. The loop guard is an `_attempt`
counter: if the fallback also fails, or the primary already *is* the fallback model, it raises
`GatewayError` instead of retrying again. Every call returns latency and token usage, so the
gateway is also the single place where cost is measured.

**Fallback proof** (`summary.json → fallback_demo`, real calls):

| Case | What happened |
|---|---|
| Primary model does not exist | `NotFoundError` → answered by `llama3.2:3b` ("Positive"), 11.6 s |
| Primary times out (0.01 s limit forced on `llama3.1:8b`) | `litellm.Timeout` → `llama3.2:3b` explained the `IndexError`, 31.1 s |
| Primary *and* fallback fail (simulated outage) | `GatewayError` after **2** attempts, no loop |

7 unit tests (`starter/test_gateway.py`, LiteLLM faked, so no Ollama needed) cover routing, the
unknown task, one fallback, a failing fallback (exactly 2 calls) and primary == fallback (1 call).

---

## 2. Results: latency and cost per route (20 routed runs + baselines)

Each model was warmed up once before measuring, so load time is excluded.
Local cost is **$0** for every call. To show what the same traffic would cost with a hosted
provider, each call's measured tokens are priced with LiteLLM's published prices for a
hosted model of the same tier: small/mid → `gpt-4o-mini` ($0.15 / $0.60 per 1M tokens in/out),
strong → `gpt-4o` ($2.50 / $10 per 1M).

| Route | Model | n | Mean latency | p50 | Max | Tokens in/out | Local $/req | Projected $/req | Quality |
|---|---|---|---|---|---|---|---|---|---|
| **easy (routed)** | llama3.2:1b | 10 | **0.42 s** | 0.44 s | 0.47 s | 49 / 2 | $0 | $0.0000087 | **7/10** |
| **hard (routed)** | llama3.1:8b | 10 | **52.8 s** | 55.5 s | 66.5 s | 42 / 254 | $0 | $0.0026460 | **9/10** |
| easy on strong (baseline) | llama3.1:8b | 10 | 1.43 s | 1.21 s | 3.28 s | 34 / 2 | $0 | $0.0001058 | 10/10 |
| hard on cheap (comparison) | llama3.2:1b | 10 | 14.4 s | 15.0 s | 19.0 s | 57 / 239 | $0 | $0.0001518 | ~3/10 |

**How quality was scored.** Sentiment is an exact match against my labels. For bugs, `measure.py`
scores keywords: it gave 0.90 (strong) vs 0.65 (cheap). Then I **read all 20 answers myself**.
The 8b model diagnosed 9/10 correctly; it missed only "file is closed after the `with` block".
The 1b model got about **3/10** right. It invented bugs ("f-strings are not supported for SQL
queries", "`numbers` is not defined") and missed the mutable default argument. So the keyword
score flattered the small model.

**Which model for the easy task?** The 1b model never answered "neutral", which explains all 3 of
its misses. So I ran the 10 sentiment inputs on all three models (`starter/easy_check.py`,
[`results/easy-models.md`](results/easy-models.md)):

| Model | Accuracy | Neutral correct | Mean latency |
|---|---|---|---|
| llama3.2:1b | 7/10 | 0/3 | 0.48 s |
| **llama3.2:3b** | **9/10** | 2/3 | **0.36 s** |
| llama3.1:8b | 10/10 | 3/3 | 0.97 s |

---

## 3. Recommended routing policy and projected savings

**Policy:**
1. **easy → `llama3.2:3b`** (cheap tier). It gets 9/10, is the fastest, and costs the same as the 1b
   tier when hosted. I would not use the 1b model: 70% accuracy, and it cannot see neutral.
2. **hard → `llama3.1:8b`** (strong tier). It has no cheap substitute: the small model's
   explanations were mostly wrong, and a confident wrong bug explanation costs a developer more
   than the model call saves.
3. **Fallback per task, always a *different* model:** easy 3b → 8b, hard 8b → 3b (degraded but
   available), at most one retry. With the current single `FALLBACK_MODEL` this means
   `FALLBACK_MODEL=ollama/llama3.1:8b` for the easy service.
4. **Cap output tokens on the hard route.** 96% of a hard request's projected cost is output
   tokens (254 out vs 42 in). A "max 120 words" instruction or `max_tokens` (~160 tokens) would cut
   hard-route cost by about a third, more than any routing change.

**Savings vs. "always use the strong model"** (projected hosted prices, per request: easy
cheap $0.0000087, easy strong $0.0001058, hard strong $0.002646):

| Traffic mix (easy / hard) | Routed $ per 1,000 req | Always-strong $ per 1,000 req | Savings |
|---|---|---|---|
| 50 / 50 (this assignment's 20 runs) | $1.33 | $1.38 | **3.5%** |
| 80 / 20 | $0.54 | $0.61 | **12.7%** |
| 95 / 5 (typical: classification is high volume) | $0.14 | $0.23 | **39.6%** |

Per easy request, routing saves **92%** of the cost ($0.0000087 vs $0.0001058) and is about 3×
faster (0.36–0.42 s vs 0.97–1.43 s locally). The total saving depends on the mix: with the hard
route this expensive, routing pays off only when easy traffic dominates. Running locally the money
cost is $0 either way, so there the gain is **latency and capacity**: the small model frees the
laptop for the 50-second hard calls.

**Honest limits:** 10 inputs per task is a small sample and only one run. CPU latency on my laptop
is much slower than a hosted API. The projected prices assume a hosted model of the same tier
would use the same number of tokens, and they price tokens, not quality (gpt-4o-mini is
probably more accurate than a local 1b model).

---

## 4. What I learned

Putting one gateway function in front of every model call made routing, fallback and
measurement a one-place change: switching a task to another model, or to a hosted provider, is
an environment variable, not a code edit. Measuring changed my plan. The "obvious" cheap model
was not good enough even for the easy task (it never said "neutral"), and on the hard task the
keyword score hid how wrong its answers were until I read them. Cost was dominated by the hard
route's output tokens, so routing alone saved only 3.5% on a 50/50 mix, while limiting output
length would save far more. Treating model calls as team infrastructure means they need what any
shared service has: config instead of hard-coded ids, timeouts, a fallback with a loop guard,
logged latency and cost per request, and a quality check, because a fast, cheap wrong answer is
not a saving.
