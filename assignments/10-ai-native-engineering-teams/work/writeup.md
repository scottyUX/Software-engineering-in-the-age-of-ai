# Week 10 Write-up: Gateway, Routing & Cost

All numbers below come from one real run of `measure.py --baseline` on my laptop
(Windows, Ollama). The raw data is in [`results/runs.csv`](results/runs.csv): 40 rows,
with every prompt, output, token count and latency. The table is in
[`results/summary.md`](results/summary.md).

## 1. Routing + fallback configuration

All model calls go through one choke point, `call_model()` in `gateway_app.py`, using
LiteLLM.

| Setting | Value used | How it's set |
|---|---|---|
| `EASY_MODEL` | `ollama/llama3.2:1b` (1.3 GB) | env var (default) |
| `HARD_MODEL` | `ollama/llama3.1:8b` (4.9 GB) | env var (default) |
| `FALLBACK_MODEL` | `ollama/llama3.2:1b` | env var (default) |
| `MODEL_TIMEOUT` | 60 s | env var (default) |

**Rules:**

- `route("easy")` uses `EASY_MODEL`, and `route("hard")` uses `HARD_MODEL`.
- Any other task raises `ValueError`.
- On *any* exception or timeout from the primary model, `call_model()` retries **once**
  on `FALLBACK_MODEL`. The retry runs with `allow_fallback=False`, and the fallback model
  never falls back to itself. That makes a loop impossible: there are at most 2 attempts.
- Each result records which model actually answered (`model`, `fell_back`, `error`).

**Keys:** none are needed for local Ollama. Hosted models (for example
`HARD_MODEL=gpt-4o-mini`) read `OPENAI_API_KEY` from the environment or a git-ignored
`.env` file. `.env.example` documents this, and no key is in the repo.

**Tests (no network):** `test_gateway.py` checks routing, fallback-once, no loop when the
fallback also fails, and $0 cost for unpriced models. Result: **7 passed**.

**Fallback on the real gateway:** I ran `python measure.py --fallback-demo` against a model
name that doesn't exist (see [`results/fallback-demo.txt`](results/fallback-demo.txt)):

```
! ollama/this-model-does-not-exist failed (NotFoundError: ... model 'this-model-does-not-exist' not found); falling back to ollama/llama3.2:1b
answered by ollama/llama3.2:1b, fell_back=True
```

No call fell back during the 40 measured requests (`fell_back = False` in every row).

## 2. Results: 10 inputs per task, two policies (40 calls)

- **"routed"** is the policy I'm proposing: easy goes to the 1B model, hard goes to the 8B
  model.
- **"strong"** is the baseline "always use the strong model": everything goes to the 8B
  model.

| Policy | Task | Model | Runs | Median latency | p90 latency | Cost / request (local) | Accuracy |
|---|---|---|---|---|---|---|---|
| routed | easy | `llama3.2:1b` | 10 | **0.07 s** | 21.67 s* | $0 | **7/10** |
| routed | hard | `llama3.1:8b` | 10 | 14.43 s | 21.14 s | $0 | manual |
| strong | easy | `llama3.1:8b` | 10 | 0.18 s | 0.23 s | $0 | **10/10** |
| strong | hard | `llama3.1:8b` | 10 | 13.28 s | 20.64 s | $0 | manual |

\* The first call to the 1B model took 21.7 s because it was loading into memory (a cold
start). The other nine took 0.07–0.32 s.

**Accuracy (easy task):** the 1B model labelled **all 3 neutral reviews wrong**. For
example, "It's a phone case. It holds the phone." got *Positive*, and "Comes in blue and
black." got *Negative*. The 8B model got all 10 right. For the hard task, I read the
outputs in `runs.csv`, and both policies used the same 8B model at temperature 0.

**Cost:** local models cost $0 per request, which says nothing about a team that pays per
token. So `measure.py` re-prices the **measured** token counts with LiteLLM's price table
for a cheap and a strong hosted model. At the time of the run:

- `gpt-4o-mini`: $0.15 / $0.60 per 1M input/output tokens
- `gpt-4o`: $2.50 / $10.00

| Policy | Easy priced as | Hard priced as | 20 requests | Per 1M requests (this mix) |
|---|---|---|---|---|
| routed | `gpt-4o-mini` | `gpt-4o` | $0.031779 | $1,589 |
| strong | `gpt-4o` | `gpt-4o` | $0.032740 | $1,637 |

Per request:

- **easy:** about $0.000009 on the cheap model vs $0.000105 on the strong one (**92%
  cheaper**)
- **hard:** about $0.0032 on the strong model, since it writes about 300 output tokens per
  answer

## 3. Recommended routing policy and savings

**Finding:** with a 50/50 mix, routing easy requests saves only **~3%** (the table above).
The hard task's long answers are **97% of the bill**, and easy requests are almost free
on any model. Routing pays off when easy traffic dominates, which is typical for
classification-style features. Here is the same measured per-request cost at other mixes:

| Traffic mix (easy : hard) | Always strong | Routed (easy → cheap) | Savings |
|---|---|---|---|
| 50 : 50 (this test) | $0.00164 | $0.00159 | 3% |
| 90 : 10 | $0.00041 | $0.00032 | **21%** |
| 99 : 1 | $0.00014 | $0.00004 | **70%** |

**Policy:**

1. **Easy, short-answer tasks** (classification, extraction) go to the **cheapest model
   that passes a small labelled eval**. That is *not* `llama3.2:1b` (7/10, it misses
   every "neutral"). Instead it is `llama3.1:8b` locally ($0, 0.18 s median, 10/10) or
   `gpt-4o-mini` hosted.
2. **Hard, long-answer tasks** go to the strong model. Most of the money is here, so the
   next saving is to test whether a mid-size model gives acceptable bug explanations. That
   test needs a quality rubric, not just a cost number.
3. **Fallback** goes to a different provider or model, with one retry. A cold start on a
   local model can take over 20 s, so the 60 s timeout should stay.

## 4. What I learned

<!-- Draft: rewrite in your own words before submitting. -->
Putting every model call behind one gateway function made routing, fallback and cost
tracking a configuration change instead of a code change. It also meant every call could
be logged with the model that actually answered. Measuring changed my mind twice. First,
the cheap model wasn't "good enough" for the easy task, because it failed one whole class.
Second, routing easy traffic barely mattered for this mix, since long answers dominate the
cost. A team should treat model choice like any other dependency, with evals, budgets and
a fallback, and re-measure whenever prompts or prices change.
