# Week 7 Submission — Tassnim-hup

**Name:** Tassnim ghellab
**ID:** 2309115423
**GitHub:** Tassnim-hup

**Project repository:** https://github.com/Tassnim-hup/ai-week07-security-scan-fix

## Summary
- **Scan:** Semgrep before and after fixes, with results saved in scan/.
- **Fixes:** SQL queries use parameter binding, CORS origins come from an environment variable, secrets come from environment variables, the frontend uses textContent instead of innerHTML (XSS), and requests is upgraded to 2.32.4.
- **Prompt injection:** the injection test results are in scan/ with a delimiter-based mitigation.
- **Result:** Semgrep reports 0 findings after the fixes. 3 tests pass.
- **Writeup:** writeup.md in the project repo, listing all fixes and open items.

## Verification
- pytest in the project repo: 3 passed.
- Semgrep (auto config) after fixes: 0 findings.
