"""Gemeinsame Fixtures: die Mini-Instanz von Hand und die vorgerechneten Tabellen (DEMO-PLAYBOOK §1b)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def tab():
    """Die vorgerechneten Tabellen der Regel und die Prüfung (precomputed.json)."""
    return json.loads((ROOT / "precomputed.json").read_text(encoding="utf-8"))
