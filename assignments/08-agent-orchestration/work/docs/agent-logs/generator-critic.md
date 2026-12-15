# Part II — generator–critic loop (task 3, ingredient scaling)

Generator and critic are **separate agent sessions**. The critic only reads the code and
the rubric (`rubric.md`); it never edits. The generator only sees the critic's verdict.

## Round 1 — Generator (commit `57eaca1`)

- New `scaling.py` (pure, no FastAPI): regex for a leading quantity — integer/decimal,
  fraction, mixed number, range; `Fraction` arithmetic; `format_amount` rounds to 2 dp and
  drops trailing zeros.
- Endpoint `GET /recipes/{id}/scaled` with `factor: float = Query(gt=0, allow_inf_nan=False)`;
  reuses `get_recipe` for the 404; writes nothing.
- 7 tests. While testing helpers by hand it hit `ZeroDivisionError` on "1/0 x" and fixed the
  regex (non-zero denominator).
- Self-reported limitations: `allow_inf_nan` depends on FastAPI version; tiny factors round
  to "0"; "12oz" and "2024 vintage" get scaled too.

## Round 1 — Critic → **REVISE**

| Rubric item | Result | Evidence (critic's words, shortened) |
|---|---|---|
| Correctness | FAIL | "2–3 eggs" (en dash) ×2 → "4–3 eggs"; "2 to 3 eggs" ×2 → "4 to 3 eggs" (only one end scaled); "2,5 kg" ×2 → "4,5 kg" |
| Edge cases | FAIL | 2-dp rounding destroys small amounts: "0.001 g yeast" ×1 → "0 g yeast"; "1 egg" ×0.0001 → "0 egg"; "1/8 tsp" ×1 → "0.12 tsp" (banker's rounding) |
| Tests | PASS (unverified) | every rubric rule has a test; none cover the defects above; pytest can't run (no FastAPI) |
| Clarity | PASS | parsing separate from endpoint, small named functions, ruff + black clean |

Required changes:
1. Accept en/em dash ranges; support " to " ranges or leave them unchanged — never scale one end only.
2. Don't scale part of a comma-decimal number ("2,5 kg").
3. Never render a positive amount as "0"; round half up ("1/8 tsp" → "0.13 tsp").
4. Tests for 1–3.

## Round 2 — Generator (commit `6f7e95b`)

- Range separator now `-`, `–`, `—` or ` to `; both ends scaled, original separator kept
  ("2–3 eggs" ×2 → "4–6 eggs", "2 to 3 eggs" ×2 → "4 to 6 eggs").
- New `_NOT_A_CLEAN_END` guard: if the quantity is followed by more number characters, a
  comma decimal, another number, or an unreadable range end, the ingredient is returned
  unchanged ("2,5 kg", "1,000 g sugar", "2 1/0 cups").
- `format_amount` uses `Decimal` + ROUND_HALF_UP: 2 dp for ≥ 0.01, 2 significant figures
  below that ("0.001 g yeast" stays, "1/8 tsp" → "0.13 tsp", "1 egg" ×0.0001 → "0.0001 egg").
- 3 new tests; 22 helper checks via `python3 -c` all pass.

## Round 2 — Critic → **REVISE**

All four round-1 changes verified fixed. But the fix introduced **one crash and regressions**:

| Rubric item | Result | Evidence |
|---|---|---|
| Correctness | FAIL | the new `\s+\d` guard blocks "count + package size": "2 400 g tins chopped tomatoes", "2 14-oz cans", "3 2-inch pieces ginger" now come back **unchanged** at ×2 (round 1 scaled them correctly); "1,000 g flour" also unchanged |
| Edge cases | FAIL | `factor=1e26` → `decimal.InvalidOperation` (default 28-digit context) → would be a 500 |
| Tests | FAIL | tests only check what must be *blocked*, never what must still scale — that is how the over-blocking slipped through |
| Clarity | PASS (caveat) | comment on `_NOT_A_CLEAN_END` says `\s+\d` is for "2 1/0" but it rejects every following number |

Required changes:
1. Narrow `\s+\d` to a broken mixed fraction only (e.g. `\s+\d+/`); "2 400 g tins" ×2 → "4 400 g tins", "3 2-inch pieces ginger" ×2 → "6 2-inch pieces ginger", "2 1/0 cups" still unchanged.
2. Thousands separators: parse them, or keep unchanged on purpose and document it; test either way.
3. Never raise for a factor the endpoint accepts (local Decimal context, or `le=` bound → 422).
4. Positive tests next to the "never scales part of a number" test.
5. Comment must match each branch of the guard exactly.

## Round 3 — Generator (commit `8f6cb89`)

- Guard narrowed to a broken mixed fraction only (`\s+\d+/`): "2 400 g tins chopped
  tomatoes" ×2 → "4 400 g tins…", "3 2-inch pieces ginger" ×2 → "6 2-inch pieces ginger";
  "2 1/0 cups" still unchanged.
- Thousands separators parsed as one number: "1,000 g flour" ×2 → "2000 g flour"
  (documented in the module docstring); "2,5 kg" still unchanged.
- `format_amount` rewritten with exact integer/`Fraction` arithmetic: no crash at
  `factor=1e26`, max float or 5e-324. Digit runs capped at 15 (avoids Python's int/str
  limit → 500) — documented.
- "2 to3" now left unchanged; guard comment lists each branch with an example.
- 4 new tests pinning what must **still** scale; 35/35 helper checks pass.

## Round 3 — Critic → ✅ **ACCEPT**

All round-2 changes verified; all round-1 cases still hold; no regressions
("2 tomatoes" → "4 tomatoes", "1 1/2-2 cups" → "3-4 cups", "2 x 400g tins" → "4 x 400g tins").
Correctness PASS, Edge cases PASS, Tests PASS (helper outputs verified; HTTP tests not run
in the sandbox), Clarity PASS.

Judged the generator's notes acceptable: the 15-digit cap (documented), "2 1/2-inch pieces"
×2 → "5-inch pieces" (ambiguous text, consistent with the leading-quantity rule), relying
on `Query(allow_inf_nan=False)` (covered by a test).

Non-blocking follow-ups it suggested: test for the 16-digit cap; a status-code assert in
one test; document the "N 1/2-inch" ambiguity; a `math.isfinite` guard in the module.

## Summary

| Round | Generator | Critic |
|---|---|---|
| 1 | first version, 7 tests | REVISE — dash/"to" ranges, comma decimals, small amounts → "0" |
| 2 | fixes all 4 | REVISE — fix over-blocked "2 400 g tins", crash at factor 1e26, no positive tests |
| 3 | fixes all 5 | **ACCEPT** |
