# Week 4 — Structuring a Repo for Agents

**Student:** Gizem Sel  
**Selected Task:** Task 2 — Click Counter  
**Coding Agent:** Claude Code v2.1.150  
**Model:** Claude Sonnet 4.6

## 1. Repository Guidance

I created a 51-line `AGENTS.md` file containing the project overview, repository structure, installation commands, testing instructions, product boundaries, and development workflow. This information should be available throughout the project because it helps the coding agent understand the application before making changes. It also prevents unnecessary modifications and encourages the preservation of existing functionality.

## 2. Scoped Instructions

I created `.claude/rules/testing.md` to define instructions specifically for test files. The rules apply to files matching `test_*.py` and `**/test_*.py`. They require behavioral testing through the public API, independent test cases, success and failure coverage, and meaningful assertions. These instructions should not be loaded for every task because they are mainly relevant when creating or modifying tests.

## 3. Reusable Workflow

I created `.claude/skills/implement-feature/SKILL.md` to define a reusable seven-step implementation procedure. It guides the agent through understanding the task, inspecting existing code, defining expected behavior, writing failing tests, implementing the feature, running the complete test suite, and summarizing the results. This workflow encourages test-driven development and reduces unnecessary changes.

## 4. Agent Discovery and Invocation

I used Claude Code as my coding agent. Since Claude Code uses `CLAUDE.md` for project-level guidance, I created this file with an `@AGENTS.md` import. The scoped testing rules are discovered through Claude Code's path-based rule mechanism. During implementation, Claude confirmed that it loaded the testing rules. The reusable skill was manually invoked using `/implement-feature`, allowing me to keep planning and implementation separate.

## 5. Planning and Review Findings

During planning, the agent identified the need for database migration to support existing SQLite databases. The implementation added a click counter and a new statistics endpoint while preserving existing behavior.

The first code review returned REVISE because a backward-compatibility test was missing and the SQL RETURNING clause introduced a SQLite version dependency. I addressed these findings by adding a migration test using a temporary database and replacing RETURNING with UPDATE and SELECT operations within the same transaction. The final review returned ACCEPT.

## 6. Reflection

This assignment demonstrated that structuring a repository for coding agents is as important as providing effective prompts. Repository-wide instructions establish shared context, scoped rules provide relevant guidance, and reusable skills create consistent development procedures.

Separating planning, implementation, and review helped identify problems that were not detected during the initial implementation. I also learned that passing tests does not necessarily guarantee that every requirement has been satisfied. Reviewing database compatibility improved the reliability of the final solution.

The final implementation passed all eight tests, including the three original regression tests and five new behavioral tests. The project remains small, focused, and easier for future coding agents to understand and modify.