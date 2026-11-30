#!/usr/bin/env bash
# Run all guardrails. Exits non-zero if ANY check fails.
set -e
black --check .
ruff check .
pytest
