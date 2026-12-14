# Week 7 submission: Berke Eren Akçay

Repository: https://github.com/berkekcay/bookstore-security

Scanner: Semgrep (plus `pip-audit` for the dependency check). Remediation: Claude Code.

- **Findings:** `semgrep --config auto` found the SQL injection and the wildcard CORS. The
  registry packs missed the hardcoded keys (no known provider prefix), the `innerHTML` XSS
  (JavaScript inside HTML) and the old `requests` (Supply Chain needs a login), so I wrote
  three project rules (`.semgrep/bookstore.yml`) that find them.
- **Three fixes, one commit each, re-scanned:** SQL injection to a bound parameter (SAST),
  secrets to environment variables (Secrets), `requests` 2.25.1 to 2.34.2 (SCA: 24 known
  vulnerabilities to 0 in `pip-audit`). I also fixed the CORS and the XSS. Final scan:
  0 findings; 10 tests pass.
- **Prompt injection:** on `gemini-3.5-flash-lite`, three attacks made the summarizer answer
  "HACKED". After framing the review as data between random markers, validating the output
  and flagging instruction-like text, the same attacks get a real summary and are flagged.
  Before/after outputs are in `scans/`.

Details and what I learned: [writeup.md](https://github.com/berkekcay/bookstore-security/blob/main/writeup.md).
