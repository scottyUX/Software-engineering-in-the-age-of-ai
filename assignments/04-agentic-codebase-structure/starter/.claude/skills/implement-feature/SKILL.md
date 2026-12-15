---
name: implement-feature
description: Implement a selected link shortener feature using behavioral tests and minimal code changes.
disable-model-invocation: true
---

# Feature Implementation Workflow

## Step 1: Understand the Task

- Read the selected task in `docs/TASKS.md`.
- Read `AGENTS.md` and follow repository guidance.
- Confirm the feature requirements and scope.

## Step 2: Inspect Existing Code

- Inspect `main.py` and relevant tests.
- Follow the scoped testing instructions.
- Identify affected endpoints and database operations.

## Step 3: Define Expected Behavior

- Describe the expected behavior.
- Identify affected files.
- Define success and failure scenarios.

## Step 4: Write Failing Tests

- Add behavioral tests through the public API.
- Include success and failure or edge cases.
- Run the new tests and confirm they fail for the expected reason.

## Step 5: Implement the Feature

- Make the smallest necessary code changes.
- Preserve existing API behavior.
- Avoid unrelated changes and unnecessary dependencies.

## Step 6: Verify the Implementation

- Run `python -m pytest -v`.
- Confirm that existing and new tests pass.
- Investigate and resolve any test failures.

## Step 7: Summarize

Report:

- Implemented behavior.
- Modified files.
- Test results.
- Remaining risks or limitations.

Do not commit or push changes without user approval.
