# AGENTS.md

## Project Overview

This project is a small URL shortening service built with Python,
FastAPI, and SQLite. It converts HTTP/HTTPS URLs into short codes
and redirects users to their original URLs.

## Repository Structure

- `main.py`: FastAPI endpoints, database operations, and Base62 encoding.
- `test_main.py`: Existing behavioral tests for the public API.
- `docs/TASKS.md`: Available feature implementation tasks.
- `requirements.txt`: Python dependencies.
- `README.md`: Project setup and usage instructions.

## Setup and Commands

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install dependencies:

    python -m pip install -r requirements.txt

Run the application:

    python -m uvicorn main:app --reload

Run all tests:

    python -m pytest -v

## Product Boundaries

- Keep the application small and focused on URL shortening.
- Preserve existing API behavior unless a task requires a change.
- Use FastAPI and SQLite without unnecessary dependencies.
- Do not introduce authentication, frontend interfaces, or
  unrelated infrastructure.
- Do not commit virtual environments, caches, or local databases.

## Change Workflow

1. Understand the selected task and inspect relevant code.
2. Add a failing behavioral test for the expected change.
3. Implement the smallest solution that satisfies the task.
4. Run the full test suite and verify existing behavior.
5. Summarize changes, test results, and remaining risks.
