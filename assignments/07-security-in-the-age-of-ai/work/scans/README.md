# Scan results

These are the scanner results from before and after the fixes. They were run on Python 3.10
in the Claude desktop VM.

**Why the rules came from a local folder:** `semgrep scan --config auto` downloads rules
from semgrep.dev. That host was blocked by the network allowlist in this environment, so
the same open-source rules were cloned from github.com/semgrep/semgrep-rules and loaded
from disk:

```bash
semgrep scan --metrics=off --config semgrep-rules/python --config semgrep-rules/javascript \
             --config semgrep-rules/html --config semgrep-rules/generic/secrets .
detect-secrets scan main.py static/index.html requirements.txt     # secrets
pip-audit -r requirements.txt                                      # SCA (dependencies)
```

Semgrep's dependency scanning (Supply Chain) and its Pro secrets rules need a Semgrep
login. Because of that, SCA was done with `pip-audit` and secrets with `detect-secrets`,
alongside the community Semgrep rules.

## Before (starter commit `fd90d94`)

Semgrep: 614 rules, 6 files, **5 findings**

| File:line | Rule | Category |
|---|---|---|
| main.py:41 | `python.fastapi.security.wildcard-cors` | SAST |
| main.py:102 | `python.lang.security.audit.formatted-sql-query` | SAST (SQLi) |
| main.py:102 | `python.sqlalchemy.security.sqlalchemy-execute-raw-query` | SAST (SQLi) |
| main.py:143 | `python.requests.best-practice.use-raise-for-status` | SAST (best practice) |
| static/index.html:10 | `html.security.audit.insecure-document-method` (innerHTML) | SAST (XSS) |

detect-secrets: **2 findings**, main.py:33 and main.py:34 (`Secret Keyword`, which are
`API_KEY` and `SECRET_TOKEN`)

pip-audit: **24 known vulnerabilities in 3 packages**. They are in `requests 2.25.1` and the
old `urllib3 1.26` it pulls in. Fixed versions go up to `requests 2.33.0`.

## After (`main`)

- Semgrep: 614 rules, 8 files, **0 findings**
- detect-secrets: **0 findings**
- pip-audit: **No known vulnerabilities found**
- pytest: **17 passed**
