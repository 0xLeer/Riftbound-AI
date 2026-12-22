"""L12 (144.3, 144.3.b): Eine Bewegung mehrerer Einheiten zum selben Ziel darf von verschiedenen Orten
ausgehen. Vorher gab es nur Bewegungen von einem Ort (Basis oder ein Schlachtfeld)."""
import pytest

from riftbound import battlefields

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import MIXED, Game, Move, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def _spiel(cards):
    ds = [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]
    g = Game(ds[0], ds[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
        bf.hidden.clear()
    for ps in g.players:
        ps.base.clear()
        ps.hand.clear()
    return g, g.active


def test_basis_und_ganking_einheit_gemeinsam(cards):
    g, p = _spiel(cards)
    basis = Unit(cards["Vanguard Sergeant"], p, exhausted=False)
    ganker = Unit(cards["Shipyard Skulker"], p, exhausted=False, temp_kw={"GANKING": 1})
    g.players[p].base.append(basis)
    g.battlefields[0].units.append(ganker)
    zug = [a for a in g.legal_actions() if isinstance(a, Move) and a.dst == 1
           and set(a.unit_ids) == {basis.uid, ganker.uid}]
    assert zug and zug[0].src == MIXED
    g.apply(zug[0])
    assert basis in g.battlefields[1].units and ganker in g.battlefields[1].units
    assert basis.exhausted and ganker.exhausted


def test_einheit_ohne_ganking_bleibt_draussen(cards):
    g, p = _spiel(cards)
    basis = Unit(cards["Vanguard Sergeant"], p, exhausted=False)
    normal = Unit(cards["Shipyard Skulker"], p, exhausted=False)       # ohne GANKING
    g.players[p].base.append(basis)
    g.battlefields[0].units.append(normal)
    if battlefields.ganking(g, 0):
        pytest.skip("Schlachtfeld 0 verleiht GANKING")
    gemischt = [a for a in g.legal_actions() if isinstance(a, Move) and a.src == MIXED]
    assert not gemischt
