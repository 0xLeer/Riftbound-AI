"""L8 (467.2.c): Der angreifende Spieler verteilt den Kampfschaden selbst. Innerhalb der Regelvorgaben
(TANK zuerst, volle tödliche Menge vor der nächsten Einheit, 467.2.c.3) tötet er die Einheiten mit dem
größten Gesamtwert, nicht einfach möglichst viele."""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Game, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def spiel(cards):
    ds = [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]
    g = Game(ds[0], ds[1], seed=1)
    for bf in g.battlefields:
        bf.units.clear()
    return g


def test_wertvollste_einheit_statt_zwei_kleiner(cards, spiel):
    g = spiel
    gross = Unit(cards["Mega-Mech"], 1, exhausted=False, damage=5)       # braucht noch 3
    klein1 = Unit(cards["Shipyard Skulker"], 1, exhausted=False, damage=2)  # braucht noch 1
    klein2 = Unit(cards["Apprentice Smith"], 1, exhausted=False)            # braucht 2
    g.battlefields[0].units += [gross, klein1, klein2]
    g._assign(3, [gross, klein1, klein2])
    assert gross.damage >= g.might(gross)                  # tödlich
    assert gross.value > klein1.value + klein2.value


def test_volle_toedliche_menge_und_rest(cards, spiel):
    g = spiel
    a = Unit(cards["Shipyard Skulker"], 1, exhausted=False)
    b = Unit(cards["Vanguard Sergeant"], 1, exhausted=False)
    g._assign(5, [a, b])
    # 467.2.c.3: höchstens eine Einheit bekommt weniger als tödlichen Schaden
    toedlich = [u for u in (a, b) if u.damage >= g.might(u)]
    assert len(toedlich) == 1 and a.damage + b.damage == 5


def test_tank_zuerst_auch_wenn_billiger(cards):
    # 815: TANK muss zuerst tödlichen Schaden bekommen, auch wenn eine andere Einheit wertvoller ist.
    ds = [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]
    g = Game(ds[0], ds[1], seed=1)
    tank = Unit(cards["Apprentice Smith"], 1, exhausted=False, temp_kw={"TANK": 1})
    wert = Unit(cards["Mega-Mech"], 1, exhausted=False, damage=6)     # braucht noch 2
    g._assign(2, [wert, tank])
    assert tank.damage >= g.might(tank) and wert.damage == 6
