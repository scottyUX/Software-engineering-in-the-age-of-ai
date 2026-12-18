# Week 10 Writeup — AI-Native Teams: Gateway, Routing & Cost

**Student:** OMAR DIAB - 220911379 · **Gateway:** LiteLLM 1.114.0 · **Models:** local
Ollama 0.40.23 on an Apple M2 with 16 GB RAM · **Tests:** 6 passed (`pytest -q`)

## 1. Routing and fallback config

| Role | Model (LiteLLM id) | Size | Env var |
|---|---|---|---|
| Easy (sentiment) | `ollama/llama3.2:1b` | 1.3 GB | `EASY_MODEL` |
| Hard (bug explanation) | `ollama/llama3.1:8b` | 4.9 GB | `HARD_MODEL` |
| Fallback | `ollama/qwen2.5:1.5b` | 1.0 GB | `FALLBACK_MODEL` |

**Rules** (`gateway_app.py`):
- `route()` looks the task up in `ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}`.
  An unknown task goes to the strong model, because sending a hard task to a weak model
  costs more than overpaying for an easy one.
- `call_model()` is the single choke point: one `litellm.completion` with
  `temperature=0` and a timeout (`LLM_TIMEOUT_S`, default 120 s; run 1 used 60 s). It returns the text, the
  model that actually answered, token counts, cost and latency.
- **Fallback:** any exception (provider error, timeout, unknown model) retries **once**
  on `FALLBACK_MODEL`. Loop guard: if the fallback fails too, or the failing model *is*
  the fallback, it raises `GatewayError` instead of retrying. The fallback comes from a
  different model family, so one bad model build cannot take down both.
- **Keys:** all three models are local, so no key is needed. To use a hosted model, set
  `HARD_MODEL=gpt-4o-mini` and `OPENAI_API_KEY` in the shell. Nothing secret is in the
  repo, and `.env` is git-ignored.

**Fallback evidence**
- Unit tests (litellm mocked) check four things: a primary error falls back exactly once;
  a failing fallback raises after 2 calls in total; a fallback model used as primary is not
  retried on itself; unknown tasks go to the strong model.
- Live, forced: `EASY_MODEL=ollama/does-not-exist` gave
  `! ollama/does-not-exist failed (NotFoundError); falling back to ollama/qwen2.5:1.5b`,
  and the answer was still "Positive".
- Live, real: in run 1 (`results/run1-timeout60/`), 9 of the 20 hard requests to the 8B
  model ran past the 60 s timeout and were answered by the fallback. That is the most
  useful finding of the week (see section 3).

## 2. Results (`results/summary.md`, run 2, timeout 120 s, 0 fallbacks)

Each pass ran 10 inputs per task (`measure.py`). **routed** is my policy; **baseline**
sends every request to the strong model. Models were warmed up first, so load time is
not counted. Local cost is $0. To make cost comparable, the measured token counts are
also priced at hosted rates: the cheap tier at gpt-4o-mini prices ($0.15 / $0.60 per 1M
tokens in/out) and the strong tier at gpt-4o prices ($2.50 / $10.00).

| Route | Model | Runs | Median latency | p90 latency | Avg tokens in/out | Actual $/req | Projected $/req | Quality |
|---|---|---|---|---|---|---|---|---|
| routed easy | llama3.2:1b | 10 | 0.06 s | 0.07 s | 49 / 2 | $0 | $0.0000086 | 7/10 |
| routed hard | llama3.1:8b | 10 | 51.3 s | 76.4 s | 42 / 311 | $0 | $0.0032150 | 10/10 |
| baseline easy | llama3.1:8b | 10 | 0.57 s | 0.59 s | 34 / 2 | $0 | $0.0001048 | 10/10 |
| baseline hard | llama3.1:8b | 10 | 50.9 s | 75.0 s | 42 / 311 | $0 | $0.0032150 | 10/10 |

**Quality checks.** Sentiment must match a hand label. A bug explanation must name the
real cause (keyword check). I read every answer to confirm the scoring. The 1B model's
3 misses were all **neutral** reviews labelled "Negative". Run 1 also shows the hard task
on the small fallback model: **4/9 correct**. For example, it said the mutable-default
bug was about "passing by reference" and that `range(1, 10)` prints 0 to 9. The 8B model
got 21/21 hard answers right across both runs.

**Projected cost for these 20 requests:** routed $0.0322 vs baseline $0.0332, a 2.9%
saving. Routing the easy task saves 92% *per easy request*, but the hard task dominates
spend: about 311 output tokens at strong-tier prices. In a 50/50 mix, easy requests are
only 3% of the bill.

## 3. Recommended routing policy

1. **Hard → strong model, always.** The small model is wrong half the time on bug
   explanations, and confidently so. That costs more in engineer time than it saves.
2. **Easy → cheap model, plus a validator that escalates.** The sentiment answer must be
   exactly one of `positive / negative / neutral`. The 1B model failed on "neutral", so
   for the easy route I would use the smallest model that passes a labelled set (here the
   local 8B already does, at $0 and 0.57 s). On a hosted stack I would use a mini-tier
   model, and send any off-label or low-confidence answer to the strong model.
3. **Cap output for the hard task** (for example "answer in at most 120 words", or
   `max_tokens`). Output tokens are 97% of hard-task cost, so this is the biggest lever.
   I did not measure it, so I make no savings claim for it.
4. **Timeout per route, not global.** At 5.7 tokens/s, a 300-token answer from the 8B
   model takes about 50 to 75 s. A 60 s timeout silently moved 9 of 20 hard requests to a
   model with 44% accuracy. The hard route needs about 120 s (or streaming), the easy
   route about 5 s. A fallback should also be logged and alerted on, not just absorbed.

**Projected savings vs "always strong"**, using the measured per-request costs:

| Share of easy traffic | Always strong ($ per 1k req) | Routed ($ per 1k req) | Saving |
|---|---|---|---|
| 50% (this test) | 1.66 | 1.61 | 2.9% |
| 80% | 0.73 | 0.65 | 10.6% |
| 90% | 0.42 | 0.33 | 20.8% |
| 95% | 0.26 | 0.17 | 35.1% |

So routing pays off when cheap requests make up most of the traffic, which is common for
classification-heavy products. With this 50/50 mix it barely matters. The decision should
come from the real traffic mix, not from the per-request ratio.

## 4. What I learned
Treating model calls as infrastructure means they get what any shared dependency gets:
one choke point, config through environment variables, timeouts, a fallback and
measurements. With that in place, changing a model is a one-line config change instead of
a code hunt. The measurement changed my plan. I expected "cheap model for easy tasks" to
be the big win, but the bill is driven by the output length of the hard task, so the
traffic mix and output caps matter more than which small model is picked. The fallback
taught the sharpest lesson: it worked exactly as coded, yet with a badly chosen timeout
it quietly replaced a 100%-accurate model with a 44%-accurate one on 9 of 20 requests,
and nothing failed loudly. A team gateway therefore needs per-route timeouts and quality
checks, plus alerts on fallback rate, not only on errors.
