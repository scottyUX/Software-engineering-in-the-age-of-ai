# Week 8 — Agent Orchestration: The Recipe Box Sprint

**Student:** Gizem Sel
**Week:** 8 — Agent Orchestration
**Project:** Recipe Box

All agents were Claude Code sessions (Opus 5.5) in **auto mode**. Evidence comes from the
terminal recordings of each session (`agent-a.log`, `agent-b.log`, `generator.log`,
`critic.log`), their start/end timestamp files, file modification times in the worktrees,
and the Git history. The agents were prompted in Turkish, so transcript excerpts below are
quoted verbatim and followed by an English translation in brackets.

---

## 1. Project Overview

Recipe Box is a small FastAPI service backed by a single SQLite file (`recipes.db`), with a
static HTML frontend. The starter offered `POST /recipes`, `GET /recipes` and
`GET /recipes/{id}`, with 3 tests. Ingredients and tags are stored as JSON text columns.

The goal of the assignment was to practise agent orchestration:

- **Part I:** run two agents at the same time on independent tasks, isolated in Git worktrees.
- **Part II:** run a generator–critic loop with at least two revision rounds.

| Task | Endpoint | Part |
|---|---|---|
| 1. Shopping List | `GET /shopping-list?ids=1,2,3` | I (Agent 1) |
| 2. Tag Filter | `GET /recipes?tag=breakfast` | I (Agent 2) |
| 3. Ingredient Scaling | `GET /recipes/{id}/scaled?factor=2` | II (Generator + Critic) |

---

## 2. Part I — Concurrent Agents

### Setup

| | Agent 1 | Agent 2 |
|---|---|---|
| Task | Shopping List | Tag Filter |
| Branch | `week8-task-a` | `week8-task-b` |
| Worktree | `~/recipe-task-a` | `~/recipe-task-b` |
| Python environment | Its own `.venv` in the worktree | Its own `.venv` in the worktree |
| New test file | `test_shopping_list.py` | `test_tag_filter.py` |
| Run time (Claude Code) | 47 s ("Brewed for 47s") | 45 s ("Sautéed for 45s") |
| Tests in its worktree | 19/19 passed (3 + 16) | 8/8 passed (3 + 5) |
| Commit | `487fa04` | `ec8aa48` |

The integration branch was `week8-selgizem`. Each agent's prompt limited it to its own
task, told it which other agent was running at the same time, and told it not to commit,
push or merge:

> "Diğer agent eş zamanlı olarak Tag Filter görevini gerçekleştiriyor. Onun çalışma alanına
> ve branch'ine müdahale etme. […] Testleri kendi worktree ve sanal ortamında çalıştır.
> Commit, push veya merge yapma."
> [The other agent is working on Tag Filter at the same time. Do not touch its workspace or
> branch. Run tests in your own worktree and virtual environment. Do not commit, push or
> merge.] — Agent 1 prompt

Agent 1's summary "Tüm paket: 19 passed, 1 warning (3 mevcut + 16 yeni)" is visible in its log. Agent 2's final
pass count was overwritten when the terminal screen redrew, so it is not legible in the
recording. The 8/8 result was verified with a terminal screenshot I took at the time, and
the Agent 2 worktree collects exactly 8 tests (`pytest --collect-only`).

Agent 1 checked its location first (`pwd; git branch --show-current; git worktree list`) and
reported: *"Baseline shows 3 tests passing on week8-task-a in …/recipe-task-a."*

### Evidence of concurrent execution

The logs record **session** open and close times, which are not the same as task start and
end times. The task-level markers are the agents' own "done" lines and the times the agents
wrote their files:

| Event | Agent 1 | Agent 2 | Source |
|---|---|---|---|
| Session opened | 23:29:28 | 23:30:45 | `agent-*-start.txt` |
| Agent wrote `main.py` and its test file | 23:30:59 | 23:31:21 | File modification times in each worktree |
| Task finished | "done 11:31 PM" (47 s run) | "done 11:31 PM" (45 s run) | Session logs |
| Session closed (`/exit`) | 23:34:20 | 23:34:49 | `agent-*-end.txt` |

Both runs lasted under 50 seconds and both finished during the same minute (11:31 PM). Their
file writes were 22 seconds apart, and Agent 1's write happened after Agent 2's session was
already open. These markers place the two runs in overlapping windows. The logs do not
contain exact per-task start times, so the overlap is inferred from these markers rather
than measured directly.

### Collision risks and how they were managed

Both agents were asked to report merge-conflict risks. Their reports matched:

- **`main.py` (medium risk).** Both tasks edit the same file. Agent 2 kept its change inside
  `list_recipes`; Agent 1 appended its endpoint at the end of the file. Agent 1 noted:
  *"Farklı bölgeler olduğu için git bunları genellikle kendisi birleştirir."* [Because they
  are different regions, Git usually merges them on its own.]
- **Route ordering.** Agent 2 warned that a new route under `/recipes/...` could interact with
  `/recipes/{recipe_id}` and should be checked after the merge.
- **Test files (low risk).** Each agent put its tests in its own new file and left
  `test_main.py` unchanged.
- **Shared database.** `recipes.db` is ignored by Git, so it cannot cause a merge conflict.
  Both agents used unique `uuid`-suffixed ingredient and tag names so their tests do not
  depend on existing rows.
- **Behavioural (non-textual) conflicts.** Agent 1 warned that a change to `_row_to_recipe`
  could break its endpoint without any text conflict, and recommended running the full suite
  after the merge.

### Integration

I reviewed both branches, committed them, and merged them into `week8-selgizem` in sequence:

```
487fa04  23:36:02  Week 8 Task 1: implement shopping list endpoint
ec8aa48  23:36:27  Week 8 Task 2: implement recipe tag filter
ff61422  23:38:19  Merge Week 8 Task 1: Shopping List
c226787  23:38:24  Merge Week 8 Task 2: Tag Filter
```

Both merges completed without conflicts; `git merge-tree` on the two merge parents also
reports a clean merge. After merging, the full suite gave **24/24 passed**.

---

## 3. Part II — Generator–Critic Loop (Task 3: Ingredient Scaling)

**Task:** `GET /recipes/{id}/scaled?factor=2` returns the recipe with ingredient quantities
scaled, for example `"200 g flour"` → `"400 g flour"`. The stored recipe must not change.

**Roles:**

- **Generator:** a Claude Code session in the main working tree. It was allowed to edit
  `main.py`, `test_ingredient_scaling.py` and, in Round 2, `README.md`.
- **Critic:** a separate Claude Code session in the same directory. It was instructed not to
  edit source or test files, only to review the diff and run tests.
- **Me:** I passed each report between the two sessions by hand.

**Rubric given to the Critic:** correctness, tests, clarity. The Critic was also told:
*"Ödevde belirtilmeyen gereksinimleri zorunlu hata olarak değerlendirme. Yapay veya gerçekte
bulunmayan hatalar üretme."* [Do not treat requirements the assignment does not state as
mandatory defects. Do not invent bugs.]

Times below are the "done" timestamps printed by each session when a turn finished.

### 3.1 Generator — Initial Implementation (done 11:41 PM, 1 min 11 s)

The Generator added the endpoint and a quantity regex to `main.py`, plus 29 tests:

- **Supported quantities:** integer, decimal, fraction, mixed number and number attached to
  a unit (`200g`).
- **Ambiguous forms left unchanged:** comma decimals, ranges such as `1-2`, division by zero.
- **Factor validation:** `factor` must be finite, `> 0` and `≤ 1000`, otherwise 422.
- **Unknown recipe:** 404.
- **Read-only:** the endpoint only reads from the database.

Reported test result:

```
pytest (tümü)                                         → 53 passed, 1 warning in 0.48s
pytest test_ingredient_scaling.py                     → 29 passed
pytest test_main.py test_shopping_list.py test_tag_filter.py → 24 passed
```

Among its listed limitations (paraphrased from Turkish), the Generator said that fractions
are returned as decimals and that Unicode fractions (`½`), written-out numbers and ranges
(`1-2`) are not scaled. It did not yet know that some unsupported forms were scaled *wrongly*
rather than left unchanged.

### 3.2 Critic — Review Round 1: CHANGES REQUIRED (done 12:01 AM, 1 min 28 s)

The Critic ran the suite on its own (`53 passed`; 24/24 existing tests; 29/29 new tests, also
in isolation). It then called `_scale_ingredient` directly so that its probes would not write
to the database. Findings:

> **1. [ORTA] Karışık sayıdan sonra virgül veya tire gelince miktar yanlış ölçekleniyor
> (main.py:155-159)**
> ```
> '2 1/2, sifted'       ×2 -> '4 1/2, sifted'        (doğrusu: '5, sifted')
> '1 1/2-2 cups flour'  ×2 -> '2 1/2-2 cups flour'
> ```
> "Sonuç hata vermeden yanlış bir miktar oluyor. Bu, kodun kendi koyduğu 'belirsizse dokunma'
> kuralına aykırı."
> [1. MEDIUM: a mixed number followed by a comma or dash is scaled wrongly. The result is a
> wrong amount with no error, which breaks the code's own "if ambiguous, don't touch" rule.]

> **2. [DÜŞÜK–ORTA] Çok büyük sayılarda endpoint 500 hatası veriyor (main.py:162-183)**
> ```
> "1"*312 + " g"      -> OverflowError: cannot convert float infinity to integer   (main.py:181)
> "1"*400 + "/1 g"    -> OverflowError: integer division result too large for a float (main.py:170)
> ```
> [2. LOW–MEDIUM: very large numbers make the endpoint return 500.]

> **3. [DÜŞÜK / nit] Çok küçük sonuçlar bilimsel gösterimle yazılıyor**
> `'1 pinch salt' ×1e-06 -> '1e-06 pinch salt'`
> [3. LOW / nit: very small results are printed in scientific notation.]

As information only, the Critic noted that `"1 - 2 cloves"` becomes `"2 - 2 cloves"` and that
`½` is not scaled. It also listed missing tests (the `factor=1000` boundary and leading
whitespace). Verdict:

> **Karar: CHANGES REQUIRED** — "1 numaralı bulgu … kullanıcıya hata vermeden yanlış miktar
> döndürüyor. 2 numaralı bulgu ise kayıtlı veriyle endpoint'i 500 hatasıyla
> çökertebiliyor."
> [Finding 1 returns a wrong amount without an error; finding 2 lets stored data crash the
> endpoint with a 500.]

### 3.3 Generator — Revision Round 1: 60 tests passed (done 12:03 AM, 1 min 32 s)

The Generator first reproduced each finding on the current code:

```
'2 1/2-3 cups' 2 -> '4 1/2-3 cups'
'1 1/2/4 cup' 2 -> '2 1/2/4 cup'
'0.001 g yeast' 0.001 -> '1e-06 g yeast'
999999999999... 500
```

Fixes:

| Finding | Fix |
|---|---|
| 1. Regex backtracking | Added a second lookahead branch `\s+\d+[.,/\-–]`, so a broken mixed number is returned unchanged |
| 2. Overflow / 500 | `try/except (ValueError, OverflowError)` plus a `math.isfinite` check; the ingredient is returned unchanged |
| 3. Missing tests | Added `factor=1000` boundary and leading-whitespace tests (no code change was needed) |
| 4. Scientific notation | `format(Decimal(...), "f")` → `"0.000001"` |

The Generator also checked that the new tests catch the old bugs. It rebuilt the
pre-revision code in a scratch copy and ran the new tests against it:

```
FAILED …test_malformed_mixed_number_is_not_partially_scaled[2 1/2-3 cups flour]
FAILED …test_malformed_mixed_number_is_not_partially_scaled[1 1/2/4 cup milk]
FAILED …test_malformed_mixed_number_is_not_partially_scaled[1 1/2.5 cups water]
FAILED …test_unrepresentably_large_quantities_are_returned_unchanged
FAILED …test_very_small_results_use_positional_notation
5 failed, 31 passed
```

The first version of its own overflow test failed for a different reason: a 306-digit number
×1000 is still finite. The Generator reported this and changed the input to 307 digits.
Final result: **60 passed** (24 existing + 36 scaling).

### 3.4 Critic — Review Round 2: APPROVED (done 12:53 AM, 49 s)

The Critic confirmed 60 passing tests and checked each Round 1 finding:

> | 1 | Karışık sayı backtracking | Çözüldü | "2 1/2, sifted", "1 1/2-2 cups flour" ve
> "1 1/2/3 cups" artık değişmeden dönüyor. Geçerli "2 1/2 cups" girdisi ×2 ile hâlâ doğru
> şekilde "5 cups" oluyor. |
> [Mixed-number backtracking: resolved. The broken inputs are now unchanged, while the valid
> "2 1/2 cups" ×2 still gives "5 cups".]

It also checked the Generator's own stated limitations, for example *"123456789012345678901
×3 sonucu 370370367037037084672 çıkıyor"* [gives …084672 because of float precision], and
judged them out of scope. New non-blocking notes:

- **[nit]** The new lookahead is over-cautious: `"2 2-inch pieces ginger"` is not scaled.
- **[nit]** `"2 1/2, sifted"` works but has no regression test.
- **[info]** `"1 –2 g"` (a spaced range) becomes `"2 –2 g"`.

> **Karar: APPROVED** — "Round 1'deki iki engelleyici bulgu … düzeltilmiş ve regresyon
> testleriyle korunuyor. … 60 testin hepsi gerçekten geçiyor."
> [Both blocking Round 1 findings are fixed and protected by regression tests; all 60 tests
> really pass.]

Optional suggestions: add the `"2 1/2, sifted"` case, and document the factor lower bound,
Unicode fractions and spaced ranges.

### 3.5 Generator — Revision Round 2: 61 tests passed (done 12:56 AM, 44 s)

The Generator added `"2 1/2, sifted"` to the parametrized regression test. The test passed
on the existing code, so `main.py` was left unchanged, as instructed. While checking
behaviour for the documentation, it found and reported two more cases that are scaled
wrongly:

```
'1 ½ cups flour' -> '2 ½ cups flour'
'1 - 2 cloves garlic' -> '2 - 2 cloves garlic'
'1 to 2 eggs' -> '2 to 2 eggs'
```

It did not fix these, because the round's rules allowed fixes only for bugs exposed by the
new test. It documented them in a new README section, *"Ingredient scaling: design notes
and limitations"*, and labelled them explicitly as *"which is wrong"*. Result: **61 passed**
(24 existing + 37 scaling).

### 3.6 Critic — Final Review (Round 3): APPROVED (done 12:58 AM, 50 s)

The Critic re-ran the suite (61/61; each file also passes alone) and confirmed every earlier
fix. It then tested the remaining edge cases more widely:

> | 1 ½ cups | 2 ½ cups | 3 cups | Yanlış |
> | 1½ cups | 2½ cups | 3 cups | Yanlış, README'de yazmıyor |
> | 1 - 2 cloves / 1 – 2 cloves | 2 - 2 / 2 – 2 | 2 - 4 | Yanlış |
> | 1 or 2 eggs | 2 or 2 eggs | 2 or 4 eggs | Yanlış, README'de yazmıyor |
> | 1-2 / 1–2 | değişmiyor | — | Güvenli |
> [Wrong outputs for Unicode-fraction mixed numbers and spaced or word ranges. `1½` and
> `1 or 2` are not mentioned in the README.]

It rated these **low** severity. Reason: TASKS.md says *"assume ingredients like '200 g
flour'"*, and the Critic had already classed spaced ranges as "info" in Rounds 1 and 2. It
added: *"Generator bu sınırlılıkları gizlemedi, README'de 'which is wrong' diye açıkça
yazdı."* [The Generator did not hide these limitations.] It proposed a lookahead extension
for a future iteration and checked every README claim against the code (all ✅, two examples
missing).

> **Karar: APPROVED** — "İki revizyon turunda istenen bütün düzeltmeler yapılmış ve regresyon
> testleriyle korunuyor. 61 testin hepsi geçiyor ve önceki 24 test bozulmamış."
> [All fixes requested across the two revision rounds are done and covered by regression
> tests; all 61 tests pass and the original 24 are intact.]

### Loop summary

| Step | Time (done) | Outcome | Tests |
|---|---|---|---|
| Generator — Initial | 11:41 PM | First implementation | 53 passed |
| Critic — Round 1 | 12:01 AM | **CHANGES REQUIRED** (2 blocking, 2 minor) | 53 passed (independent) |
| Generator — Revision 1 | 12:03 AM | 4 findings fixed, 7 tests added | 60 passed |
| Critic — Round 2 | 12:53 AM | **APPROVED** + optional suggestions | 60 passed (independent) |
| Generator — Revision 2 | 12:56 AM | Regression case + README design notes | 61 passed |
| Critic — Final (Round 3) | 12:58 AM | **APPROVED** | 61 passed (independent) |

---

## 4. Agent Autonomy and Human Supervision

| Agent | Autonomy | Limits |
|---|---|---|
| Agent 1 / Agent 2 | Claude Code **auto mode**: could read files, edit, and run shell commands and tests without asking for each step (the logs show "Allowed by auto mode") | Own worktree and branch only; one task only; no new dependencies; no commit, push or merge |
| Generator | Auto mode; could edit code and tests | Task 3 only; keep existing behaviour and the 24 existing tests; no unnecessary refactoring; no commit, push or merge |
| Critic | Auto mode, review only: read the diff and run tests | Must not edit source or test files; must not invent bugs or treat unstated requirements as defects; no commit, push or merge |

- **Worktree isolation.** In Part I, each agent had its own directory, branch and `.venv`, so
  neither could overwrite the other's files or environment.
- **Database care.** In Part II, both sessions shared one working tree. The Critic was
  therefore told that tests write to the database. It copied `recipes.db` before running the
  suite and restored it afterwards, and it probed edge cases by calling the scaling function
  directly rather than through the API.
- **What I did myself.**
  - Wrote every prompt.
  - Read every report and checked the test counts.
  - Made all commits and merges myself.
  - Decided when a round was finished.
  - Carried feedback between Generator and Critic by hand, so neither agent could see or
    change the other's work directly, and every handover went through me.
- **Honest reporting.** All prompts required real results only (*"Gerçek sonuçları kullan,
  yapılmamış işlemleri yapılmış gibi gösterme"* [Use real results; do not present undone work
  as done]).

---

## 5. Final Test Results

| Suite | Tests |
|---|---|
| Original (`test_main.py`) | 3 |
| Shopping List (`test_shopping_list.py`) | 16 |
| Tag Filter (`test_tag_filter.py`) | 5 |
| Ingredient Scaling (`test_ingredient_scaling.py`) | 37 |
| **Total** | **61 passed, 0 failed** |

Every run also shows one warning, which was present from the start and is not caused by any
of these changes:
`StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated`.

---

## 6. Known Limitations

Ingredient Scaling **returns wrong results without an error** for some formats outside the
assumed `"200 g flour"` form:

- **Unicode fractions.** A bare `½ cup` is left unchanged. However, in `1 ½ cups` and `1½ cups`
  only the `1` is scaled, so ×2 gives `2 ½ cups` instead of `3 cups`.
- **Spaced or word ranges.** In `1 - 2 cloves`, `1 – 2`, `1 to 2 eggs` and `1 or 2 eggs`, only
  the first number is scaled, so ×2 gives `2 - 2 cloves`. Only compact ranges (`1-2`, `1–2`)
  are detected and left unchanged.
- **README gaps.** The README does not yet mention the `1½` and `1 or 2` cases; the Critic
  flagged both as nits. A fix was proposed in Round 3 (extending the lookahead so that these
  forms are left unchanged) but was not implemented.

Other limitations:

- **Float precision.** Very large finite quantities lose precision; for example
  `123456789012345678901` ×3 gives `…084672`. Quantities too large to represent are returned
  unchanged.
- **No lower bound for `factor`.** Only `> 0` is enforced, so very small factors can produce
  very long decimal strings.
- **Formats never scaled.** Comma decimals (`1,5`), thousands separators (`1,000`), written
  numbers (`two`) and exponents are not supported. Some are left unchanged; `1e3 g` becomes
  `2e3 g`.
- **Over-cautious cases.** Some valid inputs are not scaled, such as `2 2-inch pieces` and
  `2 1/2, sifted`.
- **Output format.** Results are decimals (`1/2` ×3 → `1.5`). Units and plurals are not
  converted.
- **Persistent test database.** All tests write to the persistent `recipes.db`, which grows
  with each run. Tests stay independent by using unique names and their own records, but no
  isolated test database is used.

---

## 7. What I Learned

Running two agents in separate worktrees made parallel work safe and fast: each task took
under a minute and the merges were clean. I learned, though, that a clean text merge does not
guarantee compatible behaviour, so running the full test suite after merging is essential.
The generator–critic loop found real bugs that the Generator's own 29 passing tests had
missed, such as silent mis-scaling and a 500 error, and each fix became a regression test
verified to fail on the old code. Keeping the Critic review-only and carrying feedback
between the agents myself kept me in control of scope: I decided which findings blocked
approval and what each revision round was allowed to change. Finally, asking every agent to
report only real results made it easier to trust their reports and check them.
