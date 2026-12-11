"""Run pytest and print a compact failure summary."""

import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent


def main() -> int:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        check=False,
        cwd=PROJECT_DIR,
        text=True,
    )
    if result.returncode == 0:
        print("All tests passed.")
    else:
        print("Tests failed. Inspect the pytest output above for the failing test.")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
