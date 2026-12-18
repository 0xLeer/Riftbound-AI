"""Regel-Fixes aus der Lückenliste (reports/regel-luecken.md).

L10: Verteidigungs-Auslöser (383.4.f) lösen aus, wenn eine Einheit im Kampf die Verteidiger-Bezeichnung
     erhält (466.2.c.3). Der Angreifer legt seine Auslöser zuerst auf die Chain, der Verteidiger danach
     (466.2.d.1); die neuesten lösen zuerst auf (340.1). Vorher wurden "When I attack or defend" nur beim
     Angriff und "When I defend" nie ausgelöst.
L27: "-X Might" ohne Zusatz senkt Might bis 0 (143.2.c); nur "to a minimum of 1 Might" hält bei 1.
     Vorher hielt jede Verkleinerung bei 1.
"""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import Game, Unit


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
    g.bots = [None, None]
    return g, g.active, 1 - g.active


# ---------- L10: Verteidigungs-Auslöser ----------

@pytest.mark.parametrize("name", ["Ezreal - Dashing", "Graves - Blasting Through", "Forgefire Cape",
                                  "Recurve Bow"])
def test_attack_or_defend_hat_beide_ausloeser(cards, name):
    sc = script_for(cards[name])
    assert sc.on("defend") and sc.on("defend") == sc.on("attack")


def test_verteidiger_loest_aus(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    ezreal = Unit(cards["Ezreal - Dashing"], o, exhausted=False)   # verteidigt, 3 Might
    opfer = Unit(cards["Shipyard Skulker"], p, exhausted=False)    # greift an, 3 Might
    bf.units += [ezreal, opfer]
    g._combat = lambda *a, **k: None                               # nur die Auslöser, kein Kampfschaden
    g._showdown(p, 0)
    # Ezreals Verteidigungs-Auslöser trifft den Angreifer vor dem Kampfschaden
    assert opfer not in bf.units


def test_verteidigungs_ausloeser_vor_angriffs_ausloeser(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    a = Unit(cards["Ezreal - Dashing"], p, exhausted=False)
    d = Unit(cards["Ezreal - Dashing"], o, exhausted=False)
    bf.units += [a, d]
    reihenfolge = []
    alt = g._trigger
    g._trigger = lambda u, ev, loc, gear=None: (reihenfolge.append((u.owner, ev)), alt(u, ev, loc, gear))
    g._showdown(p, 0)
    kampf = [x for x in reihenfolge if x[1] in ("attack", "defend")]
    assert kampf == [(o, "defend"), (p, "attack")]    # auch der gestorbene Angreifer löst noch aus (466.2.d)


def test_ohne_verteidiger_kein_ausloeser(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    ezreal = Unit(cards["Ezreal - Dashing"], o, exhausted=False)
    g.players[o].base.append(ezreal)
    bf.units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    reihenfolge = []
    alt = g._trigger
    g._trigger = lambda u, ev, loc, gear=None: (reihenfolge.append(ev), alt(u, ev, loc, gear))
    g._showdown(p, 0)
    assert "defend" not in reihenfolge


# ---------- L27: Untergrenze beim Verkleinern ----------

def test_minus_might_bis_null(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    t = Unit(cards["Shipyard Skulker"], o, exhausted=False)       # 3 Might
    bf.units.append(t)
    g._fx_shrink(p, {"n": 4}, 0, None)
    assert g.might(t) == 0


def test_minimum_1_haelt_bei_eins(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    t = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    bf.units.append(t)
    eff = script_for(cards["Smoke Screen"]).on("resolve")
    assert eff == [("shrink", {"n": 4, "min1": True})]
    g._resolve(p, eff, source=cards["Smoke Screen"], combat_bf=0)
    assert g.might(t) == 1


def test_frigid_touch_ohne_untergrenze(cards):
    assert script_for(cards["Frigid Touch"]).on("resolve") == [("shrink", {"n": 2})]


def test_ambush_verteidiger_loest_defend_aus(cards, decks):
    from riftbound.engine import PlayCard, Rune
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    bf.units += [Unit(cards["Shipyard Skulker"], o, exhausted=False),
                 Unit(cards["Shipyard Skulker"], p, exhausted=False)]
    ereignisse = []
    alt = g._trigger
    g._trigger = lambda u, ev, loc, gear=None: (ereignisse.append((u.card.name, ev)), alt(u, ev, loc, gear))
    ezreal = cards["Ezreal - Dashing"]

    class Verteidiger:
        def __init__(self):
            self.gespielt = False

        def showdown(self, game, q, i, options):
            if q == o and not self.gespielt:
                self.gespielt = True
                return PlayCard(ezreal, dest=i)
            return None

    g.players[o].hand.append(ezreal)
    g.players[o].runes = [Rune(d) for d in ezreal.domains for _ in range(ezreal.energy + ezreal.power)]
    g.play_card = (lambda alt_play: (lambda q, a, combat_bf=None: (
        bf.units.append(Unit(a.card, q, exhausted=False)) or True) if a.card is ezreal else alt_play(q, a, combat_bf)))(g.play_card)
    g.bots = [Verteidiger(), Verteidiger()]
    g._combat = lambda *a, **k: None
    g._showdown(p, 0)
    assert ("Ezreal - Dashing", "defend") in ereignisse       # 466.2.c.3.a: kommt im Kampf dazu
