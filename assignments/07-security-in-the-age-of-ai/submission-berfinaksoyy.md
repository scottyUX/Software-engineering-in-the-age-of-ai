# Week 7: Berfin Aksoy

- **Repo:** https://github.com/berfinaksoyy/bookstore-security-week7
- **Writeup:** https://github.com/berfinaksoyy/bookstore-security-week7/blob/main/writeup.md
- **Evidence (scans, AI prompts, before/after):** https://github.com/berfinaksoyy/bookstore-security-week7/tree/main/evidence

## Summary
- **Part 1, scan:** Semgrep (`auto` + `p/secrets`) and pip-audit. Found SQL injection, wildcard CORS, hardcoded secrets (missed by Semgrep, found manually), vulnerable `urllib3`/`idna`, and XSS via `innerHTML`.
- **Part 2, three fixes with agy:**
  1. SAST: SQL injection → parameterized query + regression test
  2. Secrets: moved to environment variables + `.env.example`
  3. SCA: upgraded `requests`, pinned patched `urllib3` and `idna`
  - Re-scan: Semgrep 3 → 1 finding (CORS only), pip-audit clean, tests 7 passed.
- **Part 3, prompt injection:** the attack on `/summarize-review` (llama3.1:8b) made the model output "HACKED ..."; I mitigated it with delimiters/framing + output validation, and after the fix the attack is blocked while normal reviews are still summarized.
