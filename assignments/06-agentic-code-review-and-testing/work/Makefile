.PHONY: fmt lint test check

fmt:      ## rewrite files in place
	black .
	ruff check --fix .

lint:     ## fail on style or lint problems (no changes)
	black --check --diff .
	ruff check .

test:
	pytest

check: lint test   ## what CI runs
