"""Rückwärtstest Stufe 2 (#49): alter Parser aus Git, Effekttypen."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import rueckwaertstest  # noqa: E402


def test_effekttyp():
    assert rueckwaertstest.effekttyp("Deal 3 to all units in bases") == "Schaden"
    assert rueckwaertstest.effekttyp("[Show Off] a gear") == "Show Off (neue Mechanik)"
    assert rueckwaertstest.effekttyp("Choose a friendly unit") == "Zielwahl (Satzteil)"


def test_alter_parser_aus_git():
    alt = rueckwaertstest.lade_parser("d55893b")
    assert hasattr(alt, "script_for") and alt.__package__ == "riftbound"
