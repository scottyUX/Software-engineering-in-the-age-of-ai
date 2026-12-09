# Week 7 Submission (Security in the Age of AI): Riza Arslan

**Repository:** https://github.com/xXx0001-crybto/week7-security-bookstore

Scanned, fixed and attacked the Vulnerable Bookstore starter with Semgrep, pip-audit, Claude and a local Ollama model.

| Deliverable | Link |
|---|---|
| Writeup (findings overview, three fixes, prompt injection, what I learned) | [`writeup.md`](https://github.com/xXx0001-crybto/week7-security-bookstore/blob/main/writeup.md) |
| Scan output before and after | [`scans/`](https://github.com/xXx0001-crybto/week7-security-bookstore/tree/main/scans) |
| Live injection results | [`evidence/injection-results.md`](https://github.com/xXx0001-crybto/week7-security-bookstore/blob/main/evidence/injection-results.md) |

- **Findings:** 7 Semgrep findings (SQL injection, wildcard CORS, XSS, missing `raise_for_status`, 2 hardcoded secrets) and 4 CVEs in `requests==2.25.1`. Final scan: **0 findings**; 11 tests pass.
- **Three fixes:** parameterized SQL (SAST), secrets moved to environment variables (Secrets), `requests` upgraded to 2.34.2 (SCA). Each is its own commit with a re-scan.
- **Prompt injection:** on the starter prompt, `llama3.1:8b` was hijacked in **10 of 20** live attempts. With the mitigation (system message, fenced and sanitized review, untrusted output) it was hijacked in **0 of 20**.
