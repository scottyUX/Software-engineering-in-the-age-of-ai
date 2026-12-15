# Quality review of benchmark outputs (v2: EASY_MODEL = llama3.2:3b)

Source data: `results/benchmark_runs.json` (v2 benchmark, 2026-12-13). The v1 review of the
llama3.2:1b run is kept unchanged in `results/v1_llama3.2-1b/quality_review.md`.

Reviewer: the AI coding assistant (Claude) that built the gateway. It read each full output
against the rubric below. Single reviewer, no blinding: the scores are indicative, not a
validated benchmark, and the student should spot-check them.

Quality target: our own goal, **not** an assignment requirement. The cheap tier should
reach **≥ 90% sentiment accuracy**.

## How the small model was changed (no benchmark tuning)

The prompt and the model were chosen on a **separate 24-sentence dev set** (8 positive,
8 negative, 8 neutral). The dev set lives in `select_small_model.py`, and the script
asserts that it does not overlap the benchmark inputs. The benchmark inputs were not
changed. Results are in `results/sentiment_selection.json`:

| Model | Prompt | Dev accuracy | Positive | Negative | Neutral | Off-format | Avg latency |
| --- | --- | --- | --- | --- | --- | --- | --- |
| llama3.2:1b | v1_starter | 16/24 (66.7%) | 8/8 | 8/8 | 0/8 | 0 | 0.155 s |
| llama3.2:1b | v2_defined | 8/24 (33.3%) | 0/8 | 0/8 | 8/8 | 0 | 0.163 s |
| **llama3.2:3b** | **v1_starter** | **22/24 (91.7%)** | 8/8 | 8/8 | 6/8 | 0 | 0.238 s |
| llama3.2:3b | v2_defined | 23/24 (95.8%) | 7/8 | 8/8 | 8/8 | 0 | 0.223 s |
| llama3.1:8b | v1_starter | 21/24 (87.5%) | 7/8 | 7/8 | 7/8 | 2 | 0.423 s |
| llama3.1:8b | v2_defined | 16/24 (66.7%) | 2/8 | 6/8 | 8/8 | 5 | 0.393 s |

Decision: **llama3.2:3b with the unchanged starter prompt (v1).**
- The prompt fix (v2) did not help the 1B model. It collapsed to "neutral" for every input.
- v2 also hurt the 8B baseline, which started answering with emotion words such as
  "amazing" or "happy".
- 3B + v2 is only 1/24 better than 3B + v1. That gap is too small to justify a prompt that
  is fragile across models and would make the baseline comparison unfair.

## Sentiment on the 10 benchmark inputs: before vs after

"Strict" means the first label word found in the output equals the expected label
(`benchmark.parse_sentiment`). "Lenient" is a manual reading in which an off-format but
clearly correct word counts as correct.

| Input | Expected | v1 routed: llama3.2:1b | **v2 routed: llama3.2:3b** | Baseline: llama3.1:8b (v1 and v2 identical) |
| --- | --- | --- | --- | --- |
| S01 | positive | Positive ✓ | Positive ✓ | Positive. ✓ |
| S02 | negative | Negative. ✓ | Negative. ✓ | Negative. ✓ |
| S03 | neutral | Positive ✗ | **Neutral. ✓** | Neutral. ✓ |
| S04 | positive | Positive ✓ | Positive ✓ | Positive. ✓ |
| S05 | negative | Negative. ✓ | Negative. ✓ | Terrible. (off-format, lenient ✓) |
| S06 | neutral | Negative. ✗ | Negative ✗ | Neutral. ✓ |
| S07 | positive | Positive ✓ | Positive ✓ | Positive. ✓ |
| S08 | negative | Negative ✓ | Negative ✓ | Negative. ✓ |
| S09 | neutral | Positive ✗ | **Neutral. ✓** | Neutral. ✓ |
| S10 | positive | Impressive. (lenient ✓) | **Positive ✓** | Impressive. (off-format, lenient ✓) |
| **Strict** | | 6/10 (60%) | **9/10 (90%)** | 8/10 (80%) |
| **Lenient** | | 7/10 (70%) | **9/10 (90%)** | 10/10 (100%) |
| Neutral | | 0/3 | **2/3** | 3/3 |

The 3B model reaches the 90% target on the benchmark (and 91.7% on the dev set). It still
misses one neutral sentence (S06, a schedule change). On strict scoring it beats the 8B
model, which twice ignored the one-word format. On lenient scoring it is one input behind
the 8B model.

## Bug explanation

Rubric per output: **I** = bug identified, **C** = cause explained correctly, **F** =
appropriate fix, **L** = clear and free of misleading statements. Each criterion scores
1 / 0.5 / 0, for a maximum of 40 per model.

Even at temperature 0, three 8B outputs (B03, B06, B08) came out different from v1, which
is GPU non-determinism. I re-scored those three; the other seven outputs were byte-for-byte
identical to v1, so their v1 scores were kept.

| Input (intended bug) | llama3.1:8b routed (v2) | llama3.2:3b probe (v2) | Notes on 3B | llama3.2:1b probe (v1) |
| --- | --- | --- | --- | --- |
| B01 empty list | 3.5 (unchanged) | 1/1/1/0.5 = 3.5 | returns `None or "No values provided"` (odd idiom) | 4 |
| B02 `items[len(items)]` | 4 (unchanged) | 1/1/1/0.5 = 3.5 | wrong side remark that `items[-len(items)]` also works | 1.5 |
| B03 mutable default | 1/1/1/1 = 4 (re-scored; correct example) | 1/1/1/0.5 = 3.5 | irrelevant thread-safety framing | 0.5 |
| B04 `=` vs `==` | 3.5 (unchanged) | 1/1/1/1 = 4 | correct | 3.5 |
| B05 `range(1, 10)` | 2 (unchanged) | 0.5/0/0.5/0.5 = 1.5 | claims the loop "skips 1"; `range(0, 10)` gives 10 but for the wrong reason | 2 |
| B06 file never closed | 1/1/1/1 = 4 (re-scored; same content) | 0.5/0.5/1/0.5 = 2.5 | focuses on exceptions plus a wrong "read on a directory/socket" claim; `with open` fixes it | 3 |
| B07 mutate while iterating | 3.5 (unchanged) | 1/0.5/1/1 = 3.5 | mentions a possible IndexError (wrong); `nums[:]` fix is correct | 0 |
| B08 `+` vs `*` | 1/0.5/1/0.5 = 3 (re-scored; muddled "data types" sentence, right fix) | 0/0/0/0.5 = 0.5 | talks about negative inputs and keeps `+` | 0.5 |
| B09 wrong not-found return | 3 (unchanged) | 0.5/0.5/1/1 = 3 | IndexError focus, also notes returning the first user is wrong; `return None` | 1.5 |
| B10 missing base case | 4 (unchanged) | 1/1/1/1 = 4 | base cases plus memoised version, RecursionError | 2.5 |
| **Total** | **34.5/40 (86%)** | **29.5/40 (74%)** | | 19/40 (48%) |
| **Identified (I=1) and fixed (F=1)** | **8/10** | **6/10** | | 3/10 |

The 3B model is much better than 1B on the hard task, but still clearly behind 8B. It fails
B08 completely and confuses B05. Bug explanation stays on `HARD_MODEL`.

The keyword check in `benchmark.py` still overestimates quality: it gives the 3B probe 10/10
"identified" and 8/10 "fix", against 6/10 by manual review. Treat it as a smoke test only.

Input caveat (unchanged): for B07 the specific list `[1, 2, 3, 4]` happens to print the
intended `[1, 3]`. The bug only shows for inputs such as `[2, 4]`.
