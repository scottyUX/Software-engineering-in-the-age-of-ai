# Assignment 4 Writeup — Structuring a Repo for Agents

## 1. Repository Guidance (`AGENTS.md`)
In `AGENTS.md`, I put a quick summary of what the link shortener does, where the main files are (`main.py`, `tests/test_main.py`, `docs/TASKS.md`, `links.db`), how to install dependencies, run the server, and run `pytest`, plus the boundaries of the project and a short change workflow (`understand → test → implement → verify`). All of this belongs at the root because pretty much any task needs this baseline context—otherwise an agent might waste time searching for files, guessing how to run tests, or trying to overcomplicate a tiny single-file app.

## 2. Scoped Instruction (`tests/AGENTS.md`)
I put the testing rules in `tests/AGENTS.md` so they only apply when working on tests: test through the public endpoints with `TestClient`, cover both happy paths and failure cases, keep tests independent of run order, and check actual HTTP behavior instead of internal database details. I also moved `test_main.py` into `tests/test_main.py` so these rules actually activate whenever the agent edits or reads the test file. Keeping this out of the root `AGENTS.md` makes sense because you don't need testing rules taking up context when you're just reading `docs/TASKS.md` or planning an endpoint.

## 3. Reusable Workflow (`.agents/skills/implement-feature/SKILL.md`)
I put the repeatable feature workflow into an `implement-feature` skill. It walks through seven steps: read the task and repo guidance, inspect `main.py` and the tests, state what behavior and files will change, write a failing behavioral test first, make the smallest edit in `main.py` to pass, run `pytest`, and summarize the changes and any leftover risks.

## 4. How Antigravity Discovers and Invokes Each Artifact
Antigravity walks up from the working directory to the repo root to find customizations:
- **`AGENTS.md`:** Loaded automatically as project-wide rules.
- **`tests/AGENTS.md`:** Automatically picked up when working on files inside `tests/`.
- **`.agents/skills/implement-feature/SKILL.md`:** Only its `name` and `description` are shown at first, and Antigravity loads the full `SKILL.md` steps when it's time to implement a feature.

## 5. What Planning and Review Improved
Having a separate planning step before editing caught an easy-to-miss bug: `links.db` already existed on disk from earlier test runs, so just adding a `clicks` column to `CREATE TABLE IF NOT EXISTS` wouldn't have updated the existing table. Checking `PRAGMA table_info(links)` and running `ALTER TABLE` if `clicks` is missing kept the app from crashing on the existing database.

## 6. What I Learned
Setting up a repo for an agent is a lot like onboarding someone new: keep the main overview short, put specialized rules only where they matter, and turn repeated steps into a checklist. Splitting work into plan, implement, and review made the change cleaner and caught that database issue before any code was written.
