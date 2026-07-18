"""Root conftest: make the repo root importable so `import dashboard.app`
resolves in tests, mirroring the `sys.path.insert` pattern already used by
scripts/*.py (dashboard/ is not part of the installed `skillbridge` package).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
