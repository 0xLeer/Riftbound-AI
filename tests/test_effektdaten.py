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


# ---------- Effektdaten wirken in der Engine (Review #86) ----------

from riftbound.decks import auto_deck, legends  # noqa: E402
from riftbound.engine import Activate, Game, GearInst, PlayCard, Unit, is_gear, is_spell  # noqa: E402


@pytest.fixture(scope="module")
def decks(cards):
    return [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]


def _spiel(decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
    return g, g.active, 1 - g.active


def test_self_discount_aus_json_wirkt(cards, decks):
    # Hold 'Em: "This costs 2 less if you've played a unit or gear to a battlefield this turn."
    g, p, _ = _spiel(decks)
    c = cards["Hold 'Em"]
    g.players[p].played_to_bf = False
    voll = g.cost(p, c)[0]
    g.players[p].played_to_bf = True
    assert g.cost(p, c)[0] == voll - 2


def test_cond_might_aus_json_wirkt(cards, decks):
    # Steadfast Outrider: +2 Might bei 2 oder mehr anderen eigenen Einheiten/Ausrüstung am Schlachtfeld
    g, p, _ = _spiel(decks)
    u = Unit(cards["Steadfast Outrider"], p)
    g.battlefields[0].units.append(u)
    assert g.might(u) == 3
    g.battlefields[0].units += [Unit(cards["Bilgewater Tracker"], p), Unit(cards["War Scout"], p)]
    assert g.might(u) == 5


def test_deploy_ausloeser_aus_json(cards, decks):
    # The Good Stuff: "When you hold here, return this to its owner's hand."
    g, p, _ = _spiel(decks)
    gi = GearInst(cards["The Good Stuff"], loc=0)
    g.players[p].gear.append(gi)
    g._gear_trigger(p, "hold", 0)
    assert gi not in g.players[p].gear and cards["The Good Stuff"] in g.players[p].hand
    # Pillaged Armory: "When you conquer here, BUFF a friendly unit."
    u = Unit(cards["War Scout"], p)
    g.battlefields[0].units.append(u)
    g.players[p].gear.append(GearInst(cards["Pillaged Armory"], loc=0))
    g._gear_trigger(p, "conquer", 0)
    assert u.buff == 1


def test_faehigkeit_aus_json_ist_aktivierbar(cards, decks):
    # Resplendent Rostrum (Ausrüstung laut Text): "exhaust: Draw 1 and channel 1 rune exhausted."
    g, p, _ = _spiel(decks)
    gi = GearInst(cards["Resplendent Rostrum"])
    g.players[p].gear.append(gi)
    acts = [a for a in g.ability_actions(p, None) if a.source_uid == gi.uid]
    assert acts
    hand, runen = len(g.players[p].hand), len(g.players[p].runes)
    assert g.activate(p, acts[0])
    assert gi.exhausted and len(g.players[p].hand) == hand + 1 and len(g.players[p].runes) == runen + 1


def test_typkorrektur_in_der_partie(cards, decks):
    # Supernova wird als Zauber gewirkt und landet im Abfall; Hunting Blind liegt als DEPLOY-Ausrüstung am Schlachtfeld
    assert is_spell(cards["Supernova"]) and is_gear(cards["Hunting Blind"])
    g, p, o = _spiel(decks)
    ziel = Unit(cards["Armored Tusker"], o)
    g.battlefields[0].units.append(ziel)
    ps = g.players[p]
    for c in ("Supernova", "Hunting Blind"):
        ps.hand.append(cards[c])
    g._payment_plan = lambda *a, **k: ([], [], [])      # Kosten sind hier nicht Gegenstand des Tests
    g._pay = lambda *a, **k: None
    assert g.play_card(p, PlayCard(cards["Supernova"], dest=-1))
    assert cards["Supernova"] in ps.trash and ziel not in g.battlefields[0].units
    assert g.play_card(p, PlayCard(cards["Hunting Blind"], dest=0))
    gi = next(x for x in ps.gear if x.card.name == "Hunting Blind")
    assert gi.loc == 0
