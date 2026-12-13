# Quality review of benchmark outputs

Source data: `results/benchmark_runs.json` (benchmark run of 2026-12-13). Reviewer: the AI
coding assistant (Claude) that built the gateway, reading each full output against the
rubric below; the student is expected to spot-check it. Single reviewer, no blinding, so
treat the scores as indicative, not as a validated benchmark.

## Sentiment (expected labels fixed before the run)

"Strict" = the first label word found in the output equals the expected label (computed
by `benchmark.parse_sentiment`). "Lenient" = manual reading: an off-format but clearly
correct word (e.g. "Impressive." for a positive review) counts as correct.

| Input | Expected | Routed: llama3.2:1b | Baseline: llama3.1:8b |
| --- | --- | --- | --- |
| S01 | positive | Positive ✓ | Positive. ✓ |
| S02 | negative | Negative. ✓ | Negative. ✓ |
| S03 | neutral | Positive ✗ | Neutral. ✓ |
| S04 | positive | Positive ✓ | Positive. ✓ |
| S05 | negative | Negative. ✓ | Terrible. (off-format, lenient ✓) |
| S06 | neutral | Negative. ✗ | Neutral. ✓ |
| S07 | positive | Positive ✓ | Positive. ✓ |
| S08 | negative | Negative ✓ | Negative. ✓ |
| S09 | neutral | Positive ✗ | Neutral. ✓ |
| S10 | positive | Impressive. (off-format, lenient ✓) | Impressive. (off-format, lenient ✓) |
| **Strict** | | **6/10** | **8/10** |
| **Lenient** | | **7/10** | **10/10** |

Finding: the 1B model got **all three neutral inputs wrong** (it pushes factual statements
to positive/negative). Both models sometimes ignore the one-word label format.

## Bug explanation

Rubric per output, each criterion scored 1 (correct), 0.5 (partly correct / contains a
factual error) or 0 (wrong/missing):
**I** = bug identified, **C** = cause explained correctly, **F** = appropriate fix,
**L** = clear and free of misleading statements. Max 4 per input, 40 per model.

| Input (intended bug) | llama3.1:8b (routed) I/C/F/L | Notes 8B | llama3.2:1b (probe) I/C/F/L | Notes 1B |
| --- | --- | --- | --- | --- |
| B01 empty list → ZeroDivisionError | 1/0.5/1/1 = 3.5 | says `len(xs)` raises the error (it is the division) | 1/1/1/1 = 4 | correct |
| B02 `items[len(items)]` IndexError | 1/1/1/1 = 4 | `items[-1]` + empty guard | 0.5/0/0.5/0.5 = 1.5 | claims bug only for <2 items, wrong guard |
| B03 mutable default argument | 1/1/1/1 = 4 | `None` sentinel | 0/0/0/0.5 = 0.5 | talks about duplicates, keeps the bug |
| B04 `=` instead of `==` | 1/0.5/1/1 = 3.5 | says it assigns; in Python it is a SyntaxError | 1/1/1/0.5 = 3.5 | alt. `'admin' in user.role` is a substring bug |
| B05 `range(1, 10)` off-by-one | 0.5/0/1/0.5 = 2 | wrongly says count stays 0; fix `range(1, 11)` right | 0.5/0/1/0.5 = 2 | confused explanation ("expected 55") |
| B06 file never closed | 1/1/1/1 = 4 | `with open` + error handling | 0.5/0.5/1/1 = 3 | focuses on exceptions, uses `with open` |
| B07 list mutated while iterating | 1/0.5/1/1 = 3.5 | wrong walk-through example | 0/0/0/0 = 0 | inverts the condition, makes it worse |
| B08 `+` instead of `*` | 1/0/1/1 = 3 | claims a TypeError (it silently returns a wrong value) | 0/0/0/0.5 = 0.5 | talks about negative numbers, keeps `+` |
| B09 returns `users[0]` when not found | 0.5/0.5/1/1 = 3 | focuses on IndexError for empty list; fix `return None` right | 0/0/1/0.5 = 1.5 | talks about duplicate names; fix right by accident |
| B10 missing base case | 1/1/1/1 = 4 | "StackOverflowError" (Python: RecursionError), minor | 1/0/1/0.5 = 2.5 | right fix, wrong reasoning |
| **Total** | **34.5/40 (86%)** | | **19/40 (48%)** | |
| **Bug identified (I=1) and fixed (F=1)** | **8/10** | | **3/10** | |

The automatic keyword check in `benchmark.py` scored the 1B model 9/10 "identified" and
8/10 "fix suggested": it badly overestimates quality (e.g. P07 mentions "remove" and
"comprehension" while proposing a wrong fix). Keyword checks are a smoke test only.

Input caveat: for B07 the specific list `[1, 2, 3, 4]` happens to print the intended
`[1, 3]`; the bug only shows for inputs like `[2, 4]`. Both models still treated it as a
bug, but the 8B model's step-by-step example was wrong.
