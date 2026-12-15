# Week 8 Write-up: Agent Orchestration (Recipe Box Sprint)

**Agents used**: Claude (Cowork) as orchestrator; separate Claude sub-agent sessions as
workers (Agent A, Agent B, Generator, Critic). Each worker is its own session with its own
context, and the only thing it shares with the others is the git repo.

Raw evidence is in [`docs/agent-logs/`](docs/agent-logs/), and in the git history
(`git log --graph`).

## Part I: Concurrent agents

**Tasks**: #2 Tag filter (Agent A) and #1 Shopping list (Agent B). I picked these two
because they touch different endpoints. Task 4 (Favorites) changes the schema, so it
would collide with everything.

**Worktree setup**

```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```

I started both agents in the same turn, so they ran at the same time (≈37 s and ≈39 s).
Each prompt included the same three rules:

- Work only inside your own worktree path.
- Never merge, rebase, push or switch branches.
- Commit on your branch, then report your merge risks.

**How I kept them from colliding**

| Risk | How it was handled |
|---|---|
| Same working directory and files on disk | A separate worktree per agent, so each has its own checkout and index |
| Same branch | Each agent had its own branch (`task-a`, `task-b`). Only I (the orchestrator) merge into `main` |
| Shared SQLite file (`recipes.db`) | Each worktree has its own `recipes.db`, and the tests create unique data (uuid suffixes, their own ids) |
| Conflicting formatting | Both agents ran black on the unformatted starter and produced byte-identical edits, so git merged them cleanly |

**Collisions that happened**:

- `task-a` merged cleanly.
- `task-b` conflicted in `test_main.py`, because both agents appended their tests to the
  end of the file. Both agents had predicted this in their reports. I resolved it by
  keeping both blocks, and `main.py` merged without conflict.
- **Lesson:** parallel work collides on "append to the end" spots, such as test files,
  route lists and changelogs, even when the features are unrelated.

## Part II: Generator–critic loop (task #3, ingredient scaling)

**Setup**:

- **Generator**: one long-lived agent session in worktree `task-c`. It reads the critic's
  verdict and revises the code.
- **Critic**: a different agent session that only reads the code and never edits it. It
  scores the work against [`docs/agent-logs/rubric.md`](docs/agent-logs/rubric.md)
  (correctness, edge cases, tests, clarity) and answers `ACCEPT` or `REVISE`.

The full transcript is in [`generator-critic.md`](docs/agent-logs/generator-critic.md).

| Round | Generator | Critic verdict | Key findings |
|---|---|---|---|
| 1 | `57eaca1`: regex parser + `Fraction`, 7 tests | **REVISE** | "2–3 eggs" ×2 → "4–3 eggs" (en dash not a range), "2,5 kg" → "4,5 kg", "0.001 g" → "0 g", half-even rounding |
| 2 | `6f7e95b`: dash/"to" ranges, comma guard, `Decimal` half-up | **REVISE** | the new guard **over-blocked** "2 400 g tins" (left unscaled), crash at `factor=1e26`, tests only checked what must be blocked |
| 3 | `8f6cb89`: narrowed guard, thousands separators, exact integer formatting, positive tests | ✅ **ACCEPT** | non-blocking follow-ups only |

The most useful moment was round 2. The generator's fix for round 1 created a regression
(a common ingredient format stopped scaling) and a crash. The critic caught both, because
it re-checked cases that used to work instead of only the ones it had asked about. It
also gave the reason the regression slipped through: there were no positive tests.

## Autonomy levels and supervision

| Agent | Allowed | Not allowed | How I supervised |
|---|---|---|---|
| A, B (parallel) | edit `main.py` and `test_main.py` in their own worktree, run lint/format, commit on their own branch | touch other paths, merge, push, switch branches | read each report, inspected the diff, did the merge and conflict resolution myself |
| Generator | same as A and B, plus new files in `task-c` | same as A and B | passed it only the critic's verdict and required changes |
| Critic | read files, run read-only checks (`python3 -c`, ruff, black --check, git diff) | edit, create or commit anything | I recorded each verdict, and the loop stops only on ACCEPT |

**Limitation:** FastAPI couldn't be installed in the agents' sandbox, so they checked
their work with `py_compile`, ruff, black and direct calls to the pure helpers. I ran the
full pytest suite after the merge (see below).

## Test results

After merging everything into `main`, I ran the suite on Python 3.10 with FastAPI
installed:

```
$ pytest
collected 26 items
test_main.py ..........................                                  [100%]
26 passed in 0.40s
```

I ran it twice more against the same `recipes.db` (26 passed both times), so the tests
don't depend on each other's data. All 26 tests passed on the first real run, even though
the agents had only been able to check their code with static checks and the pure
helpers. The critic's demand for positive tests is what caught the regression in round 2,
before any test was ever run.

## What I learned

<!-- Draft: rewrite in your own words before submitting. -->
Running agents in parallel is easy. Landing their work is the hard part: worktrees stopped
the agents from clobbering each other's files, but they still collided at the
"append here" points, and only a human or orchestrator merge resolved it. The
generator–critic loop worked best when the critic was a separate session with a fixed
rubric. It found real bugs in each round, including a regression the generator caused
while fixing the previous round. Limiting autonomy made supervision simple: the workers
can commit but never merge. That kept `main` under my control while the agents still did
most of the typing.
