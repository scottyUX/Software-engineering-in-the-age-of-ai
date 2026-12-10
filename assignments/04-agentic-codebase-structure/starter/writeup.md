# **Writeup.md**

## **1. What information did you put in AGENTS.md, and why should it be broadly available?**

AGENTS.md provides a repo-wide summary and starting point so it is able to understand the project scope and important details at a high level. I provided what the service does, location of key files, how to install, run and test, product boundaries , change workflow, and how to get clarification. This should be broadly available because these rules are general enough to apply to any context. Furthermore, this ensures every area of the repository follows the same guidelines regardless of using additional AGENT.md files, skills or other configurations.

## **2. What instruction did you scope, and when does it load?**

I scoped the testing rules within tests/Agents.md. This activates when any sort of development is being done for testing such as generating new tests and reviewing current ones. Creating this scoped instruction ensured the context doesn't cloud context for unrelated tasks such as updating documentation.

## **3. What procedure does your reusable workflow encode?**

The Implement-feature encodes a 7-step workflow as a skill: read the selected task and guidance (AGENTS.md, tests/AGENTS.md); inspect main.py and tests/test_main.py; state expected behavior and affected files; write failing behavioral tests and confirm they fail with pytest; implement the smallest change in main.py; re-run pytest to verify all tests pass; and summarize changes and remaining risks

## **4. How does your selected agent discover or invoke each artifact?**

In Antigravity, AGENT.md files are discovered hiearchically by starting from the root and working towards inner files. Skills live in the .agents/ folder. Rather than storing entire skills, the agent will store only a skill's name and description in its context and based on the job will open said skill to get more context.

## **5. What did the agent identify during the planning or review that improved the result?**

During planning for the click counter (GET /stats/{code}), inspecting the directory showed links.db already existed on disk. Because CREATE TABLE IF NOT EXISTS will not alter an existing table, checking PRAGMA table_info(links) and running ALTER TABLE in init_db() prevented a runtime no such column: clicks error. Earlier setup also caught that moving test_main.py into tests/ broke from main import app under pytest, leading to tests/conftest.py, and review flagged updating README.md to match the new paths and endpoints.

## **6. What did you learn about structuring a repository for coding agents?**

I learned that alongside having one root AGENTS.md inside your repository, you are able to have multiple of them in other parts of your repository as long as they are in some sort of folder.
These are referred to as scoped instructions, which are local to a speciifc part of the repository. For example, in this repository we created a tests/AGENTS.md which specified how to test and what to modify for testing. An agent's context is limited, therefore loading context when needed for a specific task is better than storing repo-wide context at all times.  Additionally, a repository should contain a .agents folder which acts as a root for agent customization. This is the landing spot for skills, MCP configurations, rules and hooks for an agent to use during development.
