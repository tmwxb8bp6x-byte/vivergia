"""Compatibilita' runbook: esegue la baseline del motore Dogane.

La suite sorgente vive in `../tests/test_calcolo.py`, cosi' i test restano
centralizzati insieme ai test backend. Questo file mantiene valido il comando:

    python3 motore-dogane/test_calcolo.py
"""
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]


if __name__ == "__main__":
    raise SystemExit(pytest.main(["-q", str(ROOT / "tests" / "test_calcolo.py")]))
