# Critic rubric (Part II, ingredient scaling)

The critic scores each item PASS / FAIL with evidence (file:line), then returns
`VERDICT: ACCEPT` only if every item passes, otherwise `VERDICT: REVISE` with a numbered
list of required changes.

1. **Correctness** — `GET /recipes/{id}/scaled?factor=2` returns the recipe with every
   leading quantity multiplied by `factor` ("200 g flour" → "400 g flour"); ingredients
   without a leading number are returned unchanged; unknown recipe → 404; factor must be
   > 0 (else 422); stored recipe is not modified.
2. **Edge cases** — decimals ("1.5 cups milk"), fractions ("1/2 tsp salt"), mixed
   numbers ("1 1/2 cups"), ranges or odd text do not crash; output numbers are readable
   (no "400.0", no 0.30000000000000004).
3. **Tests** — each rule above has a test, including at least one failure case; tests
   create their own data.
4. **Clarity** — small, readable functions; parsing logic separated from the endpoint;
   names say what they do; no dead code; black + ruff clean.
