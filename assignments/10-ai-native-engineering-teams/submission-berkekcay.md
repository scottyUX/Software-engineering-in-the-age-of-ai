# Week 10 submission: Berke Eren Akçay

Repository: https://github.com/berkekcay/llm-gateway-routing

- **Routing:** through LiteLLM, the easy task (sentiment) goes to `gemini-3.5-flash-lite`
  and the hard task (bug explanation) to `gemini-3.5-flash`. An unknown task raises instead
  of picking a model. Models and the key come from `.env`, which is not committed.
- **Fallback:** `call_model` retries once on `gemini-3.6-flash` after any error or timeout,
  with fallback turned off for that second call, so it cannot loop. Seven unit tests with a
  fake LiteLLM cover the rules. A demo with a nonexistent primary model falls back and
  answers.
- **Measurement:** 10 calls per route.
  - Easy: 0.55 s and $0.000009 per request, 10/10 correct.
  - Hard: 6.1 s and $0.0102 per request.
  - The always-strong baseline was cut short by the free tier's daily quota. That run also
    produced a real fallback, and a failure on both models that did not loop.
- **Policy:** cheap model for classification, strong model for reasoning, fallback on a
  different quota. Easy requests cost 99.4% less. The total saving against always-strong is
  36% for an 80/20 mix and 72% for 95/5, because the hard calls dominate the bill.

Details and what I learned: [writeup.md](https://github.com/berkekcay/llm-gateway-routing/blob/main/writeup.md).
