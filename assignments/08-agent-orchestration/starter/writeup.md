# Week 8 Writeup — Agent Orchestration

**Student:** OMAR DIAB - 220911379 · **Agents:** Claude Code 2.1.333 CLI sessions (`claude -p`), launched
and supervised from one orchestrating Claude Code session · **Result:** 115 of 115 tests pass

Prompts are in `prompts/`. Transcripts are in `transcripts/`, distilled from the raw session logs:
agent messages, tool calls, test results, with home paths redacted.

## 1. Concurrent agents
**Tasks:** shopping list (agent A) and tag filter (agent B).
```bash
git worktree add ~/recipe-task-a -b task-a
git worktree add ~/recipe-task-b -b task-b
```
Both were started at 14:12:36 UTC. B ended at 14:13:14 and A at 14:13:27, so they overlapped for
about 38 seconds.

**Keeping them apart:**
- Each had its own worktree, branch, virtualenv and `recipes.db`.
- Each prompt fixed the API decisions up front, named the other agent's task, and said what not to
  touch. A left `list_recipes` alone; B changed only that function and one helper.
- Agents could not commit. Their work was reviewed, committed and merged afterwards.

**Collisions and risks:** both edited `main.py` and `test_main.py`, yet the merges were clean and 21
tests passed together. One collision was close: both first drafts defined a test helper named `_create`
with different signatures. Both drafts were blocked by the permission check, and B's second version
used `_create_tagged`. Had B kept `_create`, git could have merged it silently and the later definition
would have broken A's tests. Worktrees separate files, not names, so the full suite must run after each merge.

## 2. Generator–critic loop: ingredient scaling
Every turn was a fresh session; the generator could edit and the critic could only read. The critic
judged correctness, tests and clarity, and its full reply became the next generator's feedback. The
loop script was told to flag any critic edits, and it flagged none.

| Round | Generator | Critic |
|---|---|---|
| 1 | First version, 79 tests | REVISE: half-scaled ranges, `1 and 1/2`, `7-grain` scaled, unreadable decimals |
| 2 | Fixed all four, 129 tests | ACCEPT, **overridden** |
| 3 | Simplified, compound amounts left unchanged | REVISE: word list misses `twelve oz`, blocks `half and half` |
| 4 | Unit and joiner rules instead | REVISE: `1 cup and a half` now half-scaled, a regression |
| 5 | One "second amount" word rule | REVISE: over-blocks `2 cups 2% milk`, rules tuned to examples |
| 6 | More patterns | REVISE: still pulled both ways, about 105 lines |
| 7 | Rewritten to a fixed contract: 60 lines | **ACCEPT**, no blocking items |

**The override.** The critic couldn't execute code, so it traced inputs by hand, and it listed
`2 lb 4 oz beef` → `4 lb 4 oz beef` as non-blocking. Running the code confirmed it. That is a wrong
recipe, and the parser was about 100 lines of regex, so it went back (`prompts/supervisor-override.md`).

**Why rounds 3–6 did not converge.** My override told the critic nothing about where to stop, and the
loop asked it to be "especially strict". Parsing English has no end, so every round it found a new
phrase, and fixes swung between half-scaling and over-blocking. Round 7 replaced that rubric with
`prompts/contract.md`: the exact forms to support, everything else unchanged, at most 60 lines. It was
accepted in one round. A first attempt at round 7 hit a usage limit and produced nothing, so it isn't counted.

**Known limits:** words aren't read as numbers (`2 eggs and one yolk` → `4 eggs and one yolk`), and
`2 cups 2% milk` is left unchanged. Both are in the contract.

## 3. Autonomy and supervision
| Role | Allowed | Not allowed |
|---|---|---|
| Agents A and B | read, edit, `pytest` | state-changing git, dependencies, the other task |
| Generator | read, edit, `pytest`; `git diff` from round 3 | state-changing git, dependencies, other endpoints |
| Critic | read, `git diff`, `pytest` | editing |
| Orchestrator | launch, review, commit, merge, override, set the contract | |

The limits held: scripts the agents tried to run outside the allowed commands were refused, and they switched to
the edit tools. One gap: in round 2 the generator printed files matching `prompts/*critic*`. Read access covered the
critic's prompt, so from round 3 the generator was told not to read `prompts/`.

## 4. What I learned
Running agents in parallel was the easy part: clear task boundaries and worktrees were enough.
The loop was harder, because a critic is only as good as its stopping rule. It accepted a real bug when
it could only reason about the code, and it never accepted once its standard had no edge. A short, testable contract
fixed in one round what four rounds of feedback could not. I would write that contract first next
time, and let the critic run the code.
