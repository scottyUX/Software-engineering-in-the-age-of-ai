# Week 7 Submission: Barış Yıldız

**Project repository:** https://github.com/babrisa/job191-week7
**Writeup:** https://github.com/babrisa/job191-week7/blob/main/writeup.md

## Summary
- **Scan:** Semgrep 1.189.0 (registry packs p/default, p/secrets, p/python, p/javascript, with metrics off) plus two custom rules for planted issues the community packs missed (a hardcoded credential, and `innerHTML` inside HTML). **SCA** via pip-audit.
- **Three fixes across categories,** done by a Claude Code remediation agent and verified by me:
  - SAST: SQL injection, now parameterized. A UNION-based exploit is shown before and after.
  - Secrets: hardcoded keys moved to env vars.
  - SCA: `requests==2.25.1` removed in favor of `httpx`, which clears 24 vulns including transitive urllib3 and idna.
  - CORS and the XSS sink were fixed too.
- **Re-scan:** Semgrep 0 findings, pip-audit 0 vulnerabilities, pytest 6 passed.
- **Prompt injection:** `{"summary":"HACKED"}` demonstrated. Mitigated with input framing (system message plus `<review>` delimiters with tag-escape neutralized). Measured over 4 attacks × 5 runs: obeyed went from **10/20 to 0/20**.
