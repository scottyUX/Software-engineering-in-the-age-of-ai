# Week 6 — AI Code Review & Testing: The Habit Tracker

**Student:** Gizem Sel  
**Implementation Agent:** Claude Code  
**AI Reviewer:** CodeRabbit  
**Development Environment:** VS Code, Python 3.14.4, FastAPI, SQLite

## 1. Guardrails Setup

The project uses Black, Ruff, and Pytest as deterministic quality guardrails.

Commands:

- `python -m pip install -r requirements.txt`
- `black main.py test_main.py`
- `black --check main.py test_main.py`
- `ruff check main.py test_main.py`
- `python -m pytest -v`

Black checks code formatting, Ruff detects linting issues, and Pytest verifies functional correctness.

To verify the testing guardrail, I created a temporary test containing an intentional assertion failure. Pytest reported one failed test and three passed tests, with an exit code of 1. After removing the temporary test, all three original tests passed again.

## 2. Task 1 — Streak

**Branch:** `week6-streak-selgizem`

**Pull Request:** https://github.com/selgizem/AI-Augmented-Software-Engineering/pull/1

**Commit:** https://github.com/selgizem/AI-Augmented-Software-Engineering/commit/e060332

### Implementation

The new streak endpoint calculates consecutive check-in days ending today. Duplicate check-ins count only once, future check-ins do not extend the streak, and unknown habit IDs return HTTP 404.

### Code Review

During the AI-assisted pre-PR review, three issues were identified:

- Tests used the persistent application database.
- The unknown-habit streak test relied on a hardcoded ID.
- Subtracting one day from `date.min` could cause an OverflowError.

These issues were addressed using isolated temporary SQLite databases, a dynamically selected unknown ID, and a minimum-date boundary check.

Two regression tests were added for the date boundary issue.

### CodeRabbit Review and Comparison

CodeRabbit completed its review successfully and reported no actionable comments in the recent review. It classified the merge risk as minimal.

The pre-PR review was particularly useful for identifying concrete edge cases and test isolation problems. CodeRabbit provided an independent review and a clear summary of the implemented behavior. However, CodeRabbit reviewed the corrected implementation, so it is not possible to determine whether it would have detected the original three issues.

### Testing Results

- Pytest: 19 passed.
- Black: Passed.
- Ruff: Passed.

## 3. Task 2 — Validation

**Branch:** `week6-validation-selgizem`

**Pull Request:** https://github.com/selgizem/AI-Augmented-Software-Engineering/pull/2

**Commit:** https://github.com/selgizem/AI-Augmented-Software-Engineering/commit/208526b

### Implementation

Pydantic validators were added to reject empty habit names, whitespace-only names, incorrect data types, malformed dates, and invalid calendar dates.

Dates must follow the exact YYYY-MM-DD format. Invalid requests return HTTP 422 with meaningful validation messages before database insertion.

The existing streak functionality was preserved.

### Code Review

The AI-assisted pre-PR review identified the following limitations and design decisions:

- Habit names do not have a maximum length.
- Previously stored invalid data is not revalidated.
- Request body validation takes precedence over checking whether a habit exists.
- The database row-counting test helper uses dynamic SQL with fixed internal table names.

These limitations were considered acceptable within the assignment scope.

### CodeRabbit Review and Comparison

CodeRabbit completed its review successfully. Its security architecture risk assessment was minimal, with partial coverage.

The pre-PR review focused on validation correctness, database integrity, edge cases, and backward compatibility. CodeRabbit provided an additional automated review and risk assessment. A successful review status alone does not demonstrate that every possible defect has been detected.

### Testing Results

- 51 additional test cases.
- All 19 previous tests preserved.
- Pytest: 70 passed.
- Black: Passed.
- Ruff: Passed.

## 4. Final Quality Verification

Both features were merged into the `week6-selgizem` branch.

| Check | Final Result |
|---|---|
| Pytest | 70 passed, 0 failed |
| Black | Passed |
| Ruff | Passed |
| Git working tree | Clean |

One existing Starlette TestClient deprecation warning remains. It does not cause test failures.

## 5. What I Learned

Deterministic guardrails provide a reliable first line of defense against formatting problems, linting issues, and functional regressions. LLM-based review can complement these tools by examining implementation logic and identifying potential edge cases. AI review is useful, but a successful review does not guarantee that the code is completely correct or secure. I would trust AI-generated code more when it is supported by comprehensive tests, careful human verification, and an independent review.

## 6. Repository and Submission Links

**Starter project:**  
https://github.com/selgizem/AI-Augmented-Software-Engineering/tree/week6-selgizem/assignments/06-agentic-code-review-and-testing/starter

**Task 1 PR:**  
https://github.com/selgizem/AI-Augmented-Software-Engineering/pull/1

**Task 2 PR:**  
https://github.com/selgizem/AI-Augmented-Software-Engineering/pull/2