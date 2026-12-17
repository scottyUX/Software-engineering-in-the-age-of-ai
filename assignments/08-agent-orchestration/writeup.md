# Week 8 Writeup: Agent Orchestration — The Recipe Box Sprint

## 1. Concurrency Notes (Part I)
- **Selected Tasks:**
  - **Task 1 (`task-a`):** Shopping list aggregation endpoint (`GET /shopping-list`) with unit tests.
  - **Task 2 (`task-b`):** Tag-based recipe filtering (`GET /recipes?tag=...`) with unit tests.
- **Worktree & Branch Setup:**
  - Isolated parallel work using two separate Git worktrees created from `main`:
    - `git worktree add ../recipe-task-a -b task-a`
    - `git worktree add ../recipe-task-b -b task-b`
  - Ran two separate VS Code Copilot Agent sessions concurrently so each agent could edit `main.py` and `test_main.py` and run `pytest` independently without file locks or branch collisions.
- **Collisions & Risks Encountered:**
  - Both tasks modified the same two files (`starter/main.py` and `starter/test_main.py`).
  - During execution, the second agent edited the `main` working directory directly while `pytest` created an untracked SQLite database (`recipes.db`), causing `git merge` to halt until uncommitted changes were staged and committed first.
  - Once `task-b` was committed on `main`, `git merge task-a` auto-merged cleanly via Git's `ort` strategy with zero conflicts, and all 7 combined tests passed before pruning both temporary worktrees.

## 2. Generator–Critic Loop Transcript (Part II — Task 3: Ingredient Scaling)
- **Target Feature:** `GET /recipes/{id}/scaled?factor=...` returning scaled ingredient quantities without mutating stored recipes.

### Round 1 — Initial Generator Implementation & Adversarial Critique
- **Generator Round 1:** Implemented `GET /recipes/{id}/scaled?factor=2` scaling leading numeric quantities and handling 404 responses (9 tests passing).
- **Critic Review #1 (40 findings):** Identified missing validation for `factor <= 0` and non-finite values, lack of support for simple fractions (`1/2 cup milk`), mixed numbers (`1 1/2 tsp salt`), and multiple quantities in a single ingredient string (`2 cans tomatoes, 1 can broth`), floating-point artifacts (`200.0` instead of `200`), and missing tests proving non-destructive repeated calls.

### Round 2 — Generator Revision & Final Critic Sign-Off
- **Generator Round 2:** Implemented strict `factor > 0` and finite validation, regex-based scaling for integers, decimals, fractions, mixed numbers, and multiple quantities per string, clean decimal formatting via `_format_quantity`, and non-destructive response copies across repeated calls—expanding the suite to **18 passing tests**.
- **Critic Review #2 (Final Sign-Off):**
  - Verified all previous blockers resolved:
    - Multiple quantities: Each matching quantity is scaled independently.
    - Clean decimals: Trailing zeroes and decimal points are removed by `_format_quantity`.
    - Non-destructive calls: Scaling creates response data without changing stored ingredients.
    - Edge-case coverage: Tests cover invalid factors, unknown and invalid IDs, repeated calls, fractions, mixed numbers, multiple quantities, and formatting in `test_main.py`.
    - Validation: `pytest -q` passes all 18 tests with no files edited during review.

## 3. Autonomy & Supervision
- **Concurrency Agents (Part I):** Operated in VS Code Copilot Agent mode with manual command approval (`Manual permissions`) so terminal commands (`pytest`, file edits) were supervised before execution while allowing autonomous multi-file edits inside each isolated worktree.
- **Generator & Critic Agents (Part II):** Separated into two distinct chat sessions so the Critic reviewed the code cold without confirmation bias from the Generator's context. The Critic was explicitly restricted to read-only review (`Do NOT edit files`), keeping all code changes owned by the Generator under human supervision.

## 4. What I Learned
Running multiple agents concurrently only speeds up development when filesystem and Git state are strictly isolated; without separate worktrees and clean working trees, shared files and test artifacts like SQLite databases quickly cause merge friction. Separating the Generator and Critic into independent sessions prevented confirmation bias and uncovered real edge cases—such as mixed fractions, multi-quantity strings, and `factor <= 0` validation—that an unchallenged single pass missed. Keeping the Critic read-only while enforcing automated `pytest` verification between rounds turned agent orchestration into a reliable, repeatable quality gate.