# Reusable Test-Failure Playbook

Use this workflow in Copilot, Antigravity, or another agent that supports saved
prompts. If the tool has no saved-command feature, paste the prompt below.

## Prompt: Run Tests and Summarize Failures

Run the focused/full test command for this repository:

```bash
cd assignments/05-agentic-codebase-structure/starter
python -m pytest -q
```

Then report:

1. The exact failing test name and file.
2. The assertion or exception message.
3. The likely source location.
4. The smallest next code change.
5. Do not edit files or rerun until the failure is understood.

If all tests pass, report the test count and a one-line success summary.

## Prompt: Prepare a Commit

Run:

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

Only summarize failures, name the exact gate that failed, and propose the smallest fix.
