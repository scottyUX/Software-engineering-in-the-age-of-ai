# Week 7: security-in-the-age-of-ai

Name: Zehra Özcan
Assignment folder: assignments/07-security-in-the-age-of-ai

Repository: https://github.com/zehraoz36/job191-08-security-in-the-age-of-ai

## Summary
- Scanned with Semgrep (plus two custom rules) and pip-audit, then fixed SQL injection, hardcoded secrets, CORS, XSS and a vulnerable requests version.
- Final Semgrep run has 0 findings, pip-audit has 0 vulnerabilities (was 24), and 9 tests pass.
- Hardened the review-summary prompt against injection: attack success went from 8/9 to 0/15.

Coding agent: Claude Code
