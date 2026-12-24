"""Pytest configuration: make the app bundle and helper scripts importable.

The application is not an installed package; it ships as plain modules under
``TurboSparx/app``. Tests import those modules directly from the repo.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "TurboSparx" / "app"
SCRIPTS = ROOT / "scripts"

for _path in (APP, SCRIPTS, ROOT):
    _text = str(_path)
    if _text not in sys.path:
        sys.path.insert(0, _text)
