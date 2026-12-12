# Week 6 — AI Code Review and Testing

## Pull requests

1. [Streak endpoint PR](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/pull/1)
   - [Feature commit: `bac3514`](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/commit/bac3514)
   - Branch: `feature/week6-streak`
   - [AI review comment](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/pull/1#issuecomment-7643590307)
2. [Validation PR](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/pull/2)
   - [Feature commit: `2bb0665`](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/commit/2bb0665)
   - Branch: `feature/week6-validation`
   - [AI review comment](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/pull/2#issuecomment-7643589815)

The guardrail setup is on
[commit `d744e59`](https://github.com/kaleb-kaspar/AI-Augmented-Software-Engineering/commit/d744e59).

## Guardrails

Commands, run from `assignments/06-agentic-code-review-and-testing/starter`:

```bash
pip install -r requirements.txt
pytest
ruff check .
black --check .
```

- `pytest` fails the build on behavior or API regressions.
- `ruff check .` catches unused imports, undefined names, import ordering, and common
  Python correctness/style issues.
- `black --check .` fails when Python files are not formatted consistently.
- `.github/workflows/week6.yml` runs the same checks in GitHub Actions.

The baseline guardrail run found two long lines in `main.py`; Black reformatted the file
and Ruff/Black then passed. This demonstrated that the guardrails catch issues that
the original test suite does not.

## Manual vs. AI review

### Streak PR

Manual review focused on the API contract, date arithmetic, unknown-habit behavior,
duplicate rows, and test isolation. I also made the current-date semantics explicit:
the streak ends at today, so a missing check-in for today produces zero. I confirmed
that future-dated check-ins do not affect the result and that duplicate check-ins do
not inflate the streak because `SELECT DISTINCT` is used.

The Copilot code reviewer found no significant issues and noted the same main surfaces:
endpoint behavior, 404 handling, duplicate check-ins, and date gaps. The AI did not
identify a problem that the manual review missed. The manual review was better for
state-changing choices such as whether a streak should require today; that is product
policy, not a purely static code defect.

### Validation PR

Manual review checked Pydantic's response shape, whitespace-only names, impossible
dates, and test database isolation. I accepted Pydantic 422 responses and used
`date.fromisoformat` plus round-trip formatting to reject both malformed and
noncanonical dates.

The Copilot code reviewer found no significant issues and agreed on the relevant
boundaries: whitespace handling, strict ISO parsing, 422 responses, and isolated test
databases. It was comparable to my review for code-level edge cases, but it did not
provide the same explicit design judgment about preserving API compatibility or
whether existing invalid database values should be migrated.

## What I learned

Deterministic guardrails and LLM review serve complementary roles: pytest proves
required behavior, format and lint tools make the build reproducible, and an AI reviewer
helps scan a diff for missed edge cases. I am comfortable using AI review as a second
pair of eyes, but not as a release decision-maker; findings still need human validation
against requirements and product semantics. The strongest workflow is to keep guardrails
mandatory, review policy-sensitive behavior manually, and treat AI comments as hypotheses
to confirm rather than as unquestionable defects.
