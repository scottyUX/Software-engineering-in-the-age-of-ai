---
name: implement-feature
description: >-
  Implement a feature from docs/TASKS.md in the Link Shortener service using a
  test-first, minimal-change workflow. Use when asked to implement a task or
  add a feature to this repository.
---

# Implement Feature Workflow

Follow these steps in order when implementing a feature in the Link Shortener:

1. **Read the task and guidance:** Read the selected task in `docs/TASKS.md`, the root `AGENTS.md`, and any scoped testing rules.
2. **Inspect code and tests:** Read `main.py` and the existing test suite to understand current endpoints, schema, and test patterns.
3. **State expected behavior and affected files:** Before editing, summarize the exact API/behavior changes (success and failure cases) and list the files that will be modified.
4. **Add a failing behavioral test:** Write behavioral tests covering the new feature's success path and at least one failure or edge case. Run `pytest` and confirm the new tests fail as expected.
5. **Implement the smallest change:** Update `main.py` with the minimal, clean code needed to satisfy the task without breaking existing endpoints or schema compatibility.
6. **Verify with `pytest`:** Run `pytest` and confirm all original and new tests pass.
7. **Summarize:** Report what changed, the test results, and any remaining edge cases or risks.
