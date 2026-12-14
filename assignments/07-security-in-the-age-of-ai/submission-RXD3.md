# Week 7 Submission — RXD3

> **Draft — not a completed hand-in yet.** The student's supplied personal reflection is staged locally and awaits explicit confirmation before the final writeup is published. This PR will remain in draft until those steps are finished.

- GitHub username: **RXD3** ([Rxd3](https://github.com/Rxd3))
- Assignment: **Security in the Age of AI**
- Project: https://github.com/Rxd3/week-07-security
- Writeup: https://github.com/Rxd3/week-07-security/blob/main/writeup.md

## Completed work

Extended the official Bookstore starter and preserved its answer-key comments.
Fixed SQL injection with bound parameters, moved hardcoded demo configuration to
environment variables, and upgraded vulnerable dependencies. Also restricted
CORS and replaced the frontend HTML sink with text rendering. Preserved actual
before/after scans, local SQL proofs and Qwen3 8B prompt-injection evidence.

## Final verification

- Pytest: **21 passed**; Black and Ruff passed.
- Final Semgrep scan: **0 findings, 0 analysis errors**.
- Supplemental pip-audit: **0 known vulnerabilities** in the locked dependencies.
- Real local injection returned `HACKED` before mitigation; the same attack now
  returns 422. A normal real Qwen summary still returns 200.
- Semgrep Community Edition and commercial login limitations, supplemental SCA,
  and the narrow injection mitigation's limits are documented in the writeup.
- [Actual finalization test output](https://github.com/Rxd3/week-07-security/blob/main/evidence/finalization-tests.json)
- [All preserved scan and model evidence](https://github.com/Rxd3/week-07-security/tree/main/evidence)
- [GitHub CI](https://github.com/Rxd3/week-07-security/actions)
