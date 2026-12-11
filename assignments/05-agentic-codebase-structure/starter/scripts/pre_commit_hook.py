"""Committed implementation for the repository pre-commit quality gate."""

import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent


def run(command: list[str]) -> bool:
    print(f"+ {' '.join(command)}")
    result = subprocess.run(command, check=False, cwd=PROJECT_DIR)
    return result.returncode == 0


def main() -> int:
    python = sys.executable
    gates = [
        [python, "-m", "ruff", "format", "--check", "."],
        [python, "-m", "ruff", "check", "."],
        [python, "-m", "pytest", "-q"],
    ]

    for command in gates:
        if not run(command):
            print("\nPre-commit gate failed; commit blocked.", file=sys.stderr)
            return 1

    print("Pre-commit gate passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
