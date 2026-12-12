| Route | Model | n | p50 latency (s) | mean (s) | max (s) | total cost ($) | cost/request ($) |
|---|---|---|---|---|---|---|---|
| easy -> EASY_MODEL | `ollama/llama3.1:8b` | 10 | 0.38 | 0.62 | 2.58 | 0.000000 | 0.0000000 |
| hard -> HARD_MODEL | `groq/openai/gpt-oss-120b` | 10 | 1.90 | 1.93 | 2.60 | 0.004808 | 0.0004808 |
| easy -> HARD_MODEL (baseline) | `groq/openai/gpt-oss-120b` | 10 | 0.51 | 0.51 | 0.70 | 0.000580 | 0.0000580 |

- Sentiment accuracy (vs. hand labels): EASY_MODEL 9/10, HARD_MODEL 10/10
- Routed total (20 calls): $0.004808; always-strong total: $0.005388; savings: 10.8%
- Fallback check: [('ollama/does-not-exist', False, 'NotFoundError'), ('groq/openai/gpt-oss-20b', True, '')] -> output `positive`

## Sample outputs
- sentiment: `This product totally changed my morning routine!` -> **Positive**
- sentiment: `Broke after two days. Waste of money.` -> **Negative**
- sentiment: `It arrived on Tuesday.` -> **Neutral**
- sentiment: `Absolutely love it, buying another for my sister.` -> **Positive**
- sentiment: `The battery dies before lunch, very disappointing.` -> **Negative.**
- sentiment: `It's a blue mug. It holds coffee.` -> **Neutral**
- sentiment: `Customer support fixed my issue in five minutes, amazing.` -> **Positive.**
- sentiment: `Smells like burnt plastic every time I turn it on.` -> **Negative**
- sentiment: `Fine, nothing special either way.` -> **Neutral**
- sentiment: `Best headphones I've owned, the noise cancelling is superb.` -> **Excellent**

- bug #1 (`def avg(xs): return sum(xs) / len(xs)`) ->

> **What’s wrong with the original function?**
> 
> ```python
> def avg(xs):
>     return sum(xs) / len(xs)
> ```
> 
> 1. **Zero‑length input** – If `xs` is an empty sequence, `len(xs)` is 0 and the code raises a `ZeroDivisionError`.  
> 2. **Python 2 integer division** – In Python 2 the expression `sum(xs) / len(xs)` performs *integer* division when both operands are `int`s, producing a truncated result (e.g. `[1, 2, 3]` → `1` instead of `2.0`). In Python 3 this is not a problem because `/` always returns a float, but many code‑bases still need to run under both interpreters.  
> 3. **Non‑numeric elements** – If
