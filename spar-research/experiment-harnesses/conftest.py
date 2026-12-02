"""Root conftest: put repo root on sys.path and register the hyphenated
experiment folders as importable packages (loan_replay, integrity)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import pkgalias  # noqa: E402

pkgalias.register_all()
