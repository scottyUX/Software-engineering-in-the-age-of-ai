import sys
from pathlib import Path

# Allow `pytest` invoked from `starter/` to import `main.py` from the parent directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
