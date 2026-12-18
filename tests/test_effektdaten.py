"""Effektdaten je Set (#86): Schema, Prüfskript und Vorrang vor dem Regex-Parser."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import effekte_pruefen as ep  # noqa: E402
from riftbound import effektdaten  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402
from riftbound.effects import _script_regex, script_for  # noqa: E402
from riftbound.engine import disarm_wert  # noqa: E402

SCHEMA = json.loads(effektdaten.SCHEMA_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def test_alle_setdateien_ohne_fehler():
    assert ep.main(["--check"]) == 0


def test_schema_lehnt_falsche_eintraege_ab():
    def fehler(karte):
        return ep.pruefe({"schema": 1, "set": "x", "karten": {"K": {"id": "x", "text": "", **karte}}}, SCHEMA, SCHEMA)
    assert fehler({"triggers": {"play": [["draw", {"n": 1}]]}}) == []
    assert fehler({"triggers": {"play": [["draw", {}]]}})                      # Pflichtparameter n fehlt
    assert fehler({"triggers": {"play": [["draw", {"n": 1, "x": 2}]]}})        # unbekannter Parameter
    assert fehler({"triggers": {"play": [["zaubern", {}]]}})                   # unbekannte Effektart
    assert fehler({"triggers": {"beim_fruehstueck": []}})                      # unbekanntes Ereignis
    assert fehler({"static": {"aura": "viel"}})                                # falscher Typ
    assert fehler({"keywords": {"FLIEGEN": 1}})                                # unbekanntes Keyword
    assert fehler({"nicht_ausdrueckbar": [{"satz": "x", "regel": "abc", "baustein": "y"}]})   # keine Regelnummer


def test_regelnummern_aus_den_core_rules():
    nums = ep._regelnummern()
    assert {"053.1", "187.12", "832.1", "437.1", "191.3.b"} <= nums
    assert "999.9" not in nums


def test_effektdaten_gewinnen_vor_regex(cards):
    # Supernova: Galerie meldet "Unit", Text ist ein Zauber ohne Might (053.2, 153); Wirkung aus rad.json
    c = cards["Supernova"]
    assert c.card_type == "Spell"
    assert script_for(c).on("resolve") == [("damage", {"n": 10, "count": 1, "who": "enemy"}), ("draw", {"n": 2})]


def test_keywords_aus_effektdaten(cards):
    # "ASSAULT 2\n, SHIELD 2": die Regex-Erkennung findet SHIELD 2 nicht (814.1)
    assert cards["Staunch Survivor"].keywords == {"ASSAULT": 2, "SHIELD": 2}
    assert disarm_wert(cards["Mysterious Chronomancer"]) == 2


def test_geaenderter_kartentext_faellt_auf_regex_zurueck(cards):
    from dataclasses import replace
    c = replace(cards["Supernova"], text="Deal 3 to a unit.")
    assert effektdaten.eintrag(c.name, c.text) is None
    assert script_for(c).on("resolve") == _script_regex(c).on("resolve")


def test_legenden_und_schlachtfelder_bleiben_beim_eigenen_code(cards):
    c = cards["Ruined Monastery"]
    assert effektdaten.eintrag(c.name, c.text)["behandelt_in"] == "riftbound/battlefields.py"
    assert script_for(c).triggers == _script_regex(c).triggers


def test_luecken_landen_in_der_ehrlichen_zaehlung(cards):
    sc = script_for(cards["Lost to the Sands"])
    assert sc.unparsed and not any(z["streng"] for z in sc.saetze if z["satz"] in sc.unparsed)
