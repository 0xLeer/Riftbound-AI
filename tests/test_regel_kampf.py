"""Kampfregeln aus der Lückenliste (reports/regel-luecken.md, #65).

L2: ASSAULT (807.1.c) und SHIELD (814.1.c) sind "+X Might als Angreifer/Verteidiger" und zählen
    daher auch dafür, ob die Einheit stirbt (467.2.c.2), nicht nur für den ausgeteilten Schaden.
L7: "When I win a combat" nur, wenn eine Seite allein übrig ist (468.3.a/d); bei Patt kein Sieg.
"""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Game, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def _kampf(decks, att_card, dfn_card, att_kw=None, dfn_kw=None, dfn_stunned=False):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    p, o = g.active, 1 - g.active
    bf = g.battlefields[0]
    bf.units.clear()
    bf.controller = o
    dfn = Unit(dfn_card, o, exhausted=False, temp_kw=dict(dfn_kw or {}), stunned=dfn_stunned)
    att = Unit(att_card, p, exhausted=False, temp_kw=dict(att_kw or {}))
    bf.units += [dfn, att]
    events = []
    orig = g._trigger
    g._trigger = lambda u, ev, *a, **k: (events.append((u, ev)), orig(u, ev, *a, **k))[1]
    g._combat(p, 0)
    return g, att, dfn, events


def test_vanilla_einheiten(cards):
    # Die Tests brauchen Einheiten ohne Text und Keywords, sonst stören Auslöser.
    for name, might in (("Shipyard Skulker", 3), ("Vanguard Sergeant", 4)):
        c = cards[name]
        assert c.might == might and not c.keywords and not c.text.strip()


def test_shield_zaehlt_beim_sterben(cards, decks):
    # 3er mit SHIELD 2 verteidigt gegen 4er: hat als Verteidiger 5 Might, überlebt 4 Schaden.
    g, att, dfn, _ = _kampf(decks, cards["Vanguard Sergeant"], cards["Shipyard Skulker"], dfn_kw={"SHIELD": 2})
    assert dfn in g.battlefields[0].units
    assert att not in g.battlefields[0].units        # 3 + 2 = 5 Schaden tötet den 4er


def test_assault_zaehlt_beim_sterben(cards, decks):
    # 3er mit ASSAULT 2 greift einen 4er an: hat als Angreifer 5 Might, überlebt 4 Schaden.
    g, att, dfn, _ = _kampf(decks, cards["Shipyard Skulker"], cards["Vanguard Sergeant"], att_kw={"ASSAULT": 2})
    assert dfn not in g.battlefields[0].units
    assert att in g.battlefields[0].units
    assert g.battlefields[0].controller == att.owner


def test_shield_gilt_nicht_fuer_angreifer(cards, decks):
    # SHIELD wirkt nur als Verteidiger: ein 3er-Angreifer mit SHIELD 2 stirbt an 4 Schaden.
    g, att, dfn, _ = _kampf(decks, cards["Shipyard Skulker"], cards["Vanguard Sergeant"], att_kw={"SHIELD": 2})
    assert att not in g.battlefields[0].units


def test_kein_kampfsieg_bei_patt(cards, decks):
    # Beide überleben (Verteidiger gestunnt, 3 Schaden gegen 4 Might): "No Result", kein win_combat.
    g, att, dfn, events = _kampf(decks, cards["Shipyard Skulker"], cards["Vanguard Sergeant"], dfn_stunned=True)
    assert dfn in g.battlefields[0].units and att in g.players[att.owner].base   # Angreifer zurückgerufen
    assert not [ev for _, ev in events if ev == "win_combat"]
    assert {u for u, ev in events if ev == "combat_end"} == {att, dfn}


def test_kampfsieg_wenn_allein_uebrig(cards, decks):
    g, att, dfn, events = _kampf(decks, cards["Vanguard Sergeant"], cards["Shipyard Skulker"])
    assert dfn not in g.battlefields[0].units
    assert (att, "win_combat") in events
