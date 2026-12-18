"""Regel-Fixes aus der Lückenliste (reports/regel-luecken.md).

L5:  Aktivierte Fähigkeiten mit ACTION/REACTION sind im Showdown nutzbar (806.1.c.2, 813.1.c.2).
     Vorher bot showdown_options nur Zauber, AMBUSH und verdeckte Karten an.
L30: QUICK-DRAW hat Reaction-Timing und legt die Ausrüstung beim Ausspielen an eine eigene Einheit an
     (819.1.b-d). Vorher war QUICK-DRAW-Ausrüstung im Showdown nicht spielbar.
"""
import pytest

from riftbound.bots import GreedyBot
from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Activate, Game, PlayCard, Rune, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def _spiel(decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
        bf.hidden.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
        ps.hand.clear()
        ps.runes = [Rune(d) for d in ("Fury", "Order", "Calm") for _ in range(4)]
    return g, g.active, 1 - g.active


# ---------- L30: QUICK-DRAW ----------

def test_quick_draw_im_showdown_spielbar_und_angelegt(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    meine = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    bf.units += [meine, Unit(cards["Shipyard Skulker"], o, exhausted=False)]
    g.players[p].base.append(Unit(cards["Mega-Mech"], p, exhausted=False))   # stärker, aber nicht im Kampf
    schwert = cards["Long Sword"]
    g.players[p].hand.append(schwert)
    opts = [a for a in g.showdown_options(p, 0) if isinstance(a, PlayCard) and a.card is schwert]
    assert opts
    assert g.play_card(p, opts[0], combat_bf=0)
    assert [x.card for x in meine.gear] == [schwert]          # 819.1.d: an eine Einheit im Kampf angelegt


def test_quick_draw_ohne_eigene_einheit_nicht_spielbar(cards, decks):
    g, p, o = _spiel(decks)
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], o, exhausted=False))
    g.players[p].hand.append(cards["Long Sword"])
    assert not any(isinstance(a, PlayCard) for a in g.showdown_options(p, 0))


def test_ausruestung_ohne_quick_draw_nicht_im_showdown(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.units += [Unit(cards["Shipyard Skulker"], p, exhausted=False),
                 Unit(cards["Shipyard Skulker"], o, exhausted=False)]
    g.players[p].hand.append(cards["B.F. Sword"])
    assert not any(isinstance(a, PlayCard) for a in g.showdown_options(p, 0))
    # Jax: "Each Equipment in your hand has QUICK-DRAW"
    g.players[p].base.append(Unit(cards["Jax - Unmatched"], p, exhausted=False))
    assert any(isinstance(a, PlayCard) and a.card.name == "B.F. Sword" for a in g.showdown_options(p, 0))


def test_bot_spielt_quick_draw_im_kampf(cards, decks):
    g, p, o = _spiel(decks)
    g.bots = [GreedyBot(), GreedyBot()]
    bf = g.battlefields[0]
    bf.units += [Unit(cards["Shipyard Skulker"], p, exhausted=False),
                 Unit(cards["Shipyard Skulker"], o, exhausted=False)]
    g.players[p].hand.append(cards["Long Sword"])
    wahl = g.bots[p].showdown(g, p, 0, g.showdown_options(p, 0))
    assert isinstance(wahl, PlayCard) and wahl.card.name == "Long Sword"


# ---------- L5: Fähigkeiten im Showdown ----------
# Azir ist derzeit die einzige Einheit mit erkannter ACTION-Fähigkeit samt Effekt. Ob sein Tausch "nützlich"
# ist, entscheidet eine Heuristik (_effects_have_use), die hier nicht Gegenstand ist; sie wird überbrückt.

def test_action_faehigkeit_im_showdown(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    azir = Unit(cards["Azir - Ascendant"], p, exhausted=False)     # "R: ACTION - ... swap"
    g.players[p].base.append(Unit(cards["Mega-Mech"], p, exhausted=False))
    bf.units += [azir, Unit(cards["Shipyard Skulker"], o, exhausted=False)]
    g._effects_have_use = lambda *a: True
    acts = [a for a in g.showdown_options(p, 0) if isinstance(a, Activate)]
    assert acts and acts[0].source_uid == azir.uid


def test_showdown_fuehrt_faehigkeit_aus(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    azir = Unit(cards["Azir - Ascendant"], p, exhausted=False)
    mech = Unit(cards["Mega-Mech"], p, exhausted=False)
    g.players[p].base.append(mech)
    bf.units += [azir, Unit(cards["Shipyard Skulker"], o, exhausted=False)]

    class Einmal:
        def __init__(self):
            self.done = False

        def showdown(self, game, q, i, options):
            acts = [a for a in options if isinstance(a, Activate)]
            if self.done or not acts:
                return None
            self.done = True
            return acts[0]

    g.bots = [Einmal(), Einmal()]
    g._effects_have_use = lambda *a: True
    g._combat = lambda *a, **k: None
    g._showdown(p, 0)
    assert mech in bf.units and azir in g.players[p].base       # Azir hat per Fähigkeit den Platz getauscht


def test_normale_faehigkeit_nicht_im_showdown(cards, decks):
    g, p, o = _spiel(decks)
    for a in g.showdown_options(p, 0):
        if isinstance(a, Activate):
            assert g.ability_of(p, a)["speed"] != "normal"
