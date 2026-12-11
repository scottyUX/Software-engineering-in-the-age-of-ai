# Assignment 5 Write-up

## Artifacts

### `AGENTS.md`

This is the cross-tool repository instruction surface. It tells agents where to run
commands, how to structure endpoint work, which commands are safe, and which operations
require approval. It maps to the repository-rule system in modern coding agents.

### `intent.md`

This states the repository's purpose and completion criteria. It narrows agent decisions
to correctness, test isolation, minimal diffs, and reversible changes. It maps to an
intent/persistence instruction that an agent loads with project context.

### Pre-commit hook

`.githooks/pre-commit` calls `scripts/pre_commit_hook.py`. The script runs Ruff format
checking, Ruff linting, and pytest. It blocks commit or push workflows that enter the
quality gate. The hook is committed and repository-configured through
`git config core.hooksPath .githooks`. This maps to an agent or Git guardrail hook.

### Reusable workflow

`docs/PLAYBOOKS.md` provides cross-agent saved-prompt text for running tests and
summarizing failures. `scripts/test_failures.py` is an executable companion for this
workflow. It maps to a saved command/workflow feature or IDE playbook.

### Subagent pattern

`docs/SUBAGENT_TRANSCRIPT.md` records the planner → implementer → reviewer process used
for the custom-alias task. The implementation and tests were kept in `main.py` and
`test_main.py`. This maps to role-specialized subagents.

## Hook evidence

- `docs/hook-blocked-evidence.txt`: captured blocked and passing terminal output.
- `docs/hook-blocked-evidence.html`: screenshot source.
- `docs/hook-blocked-evidence.png`: screenshot of the hook evidence.

The initial run blocked because `main.py` was not Ruff-formatted. After formatting and
lint fixes, Ruff format, Ruff lint, and all 9 pytest tests passed.

## What I learned

Agent-native repositories work because rules, intent, and workflows reduce ambiguity
before an agent starts editing. Guardrails catch quality problems after the agent makes
changes, while tests document the expected behavior. Separating planner, implementer,
and reviewer responsibilities creates useful checkpoints rather than one unrestricted
edit loop. Cross-tool artifacts such as `AGENTS.md` and playbooks are valuable because
they survive changes in the specific agent implementation.
