"""L29 (315.2.a, 317.1.a, 390): Phasen-Auslöser "At the start of your Beginning Phase" und "At the end of
your turn". Vorher kannte der Parser sie nicht, die Engine löste sie nie aus. Zeilen mit nicht verstandener
Bedingung oder unverstandenem Teil bleiben absichtlich ohne Wirkung (lieber nichts als falsch)."""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import Game, Rune, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def _spiel(cards):
    ds = [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]
    g = Game(ds[0], ds[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
    return g, g.active


def test_sprite_queen_zu_beginn_der_beginning_phase(cards):
    sc = script_for(cards["Sprite Queen"])
    assert sc.on("play") and sc.on("beginning")
    g, p = _spiel(cards)
    g.players[p].base.append(Unit(cards["Sprite Queen"], p, exhausted=False))
    g.end_turn()
    g.end_turn()                                  # wieder Zug von p
    assert g.active == p
    g.start_turn()
    assert any(u.token and "Sprite" in u.card.name for u in g.players[p].base)


def test_annie_am_ende_des_zuges(cards):
    g, p = _spiel(cards)
    g.players[p].base.append(Unit(cards["Annie - Dark Child"], p, exhausted=False))
    g.players[p].runes = [Rune("Fury", exhausted=True) for _ in range(4)]
    g.end_turn()
    assert sum(not r.exhausted for r in g.players[p].runes) == 2


def test_nicht_aktiver_spieler_loest_nicht_aus(cards):
    g, p = _spiel(cards)
    o = 1 - p
    g.players[o].base.append(Unit(cards["Annie - Dark Child"], o, exhausted=False))
    g.players[o].runes = [Rune("Fury", exhausted=True) for _ in range(4)]
    g.end_turn()                                  # Ende von p's Zug: "your turn" gilt nur für p
    assert all(r.exhausted for r in g.players[o].runes)


def test_bedingte_phasen_ausloeser_ohne_wirkung(cards):
    # "if I didn't conquer this turn" bzw. "if you control a facedown card": Bedingung nicht abgebildet
    for name in ("Blighted Battleaxe", "Mushroom Pouch", "Coalesced Energy"):
        sc = script_for(cards[name])
        assert not sc.on("end_turn") and not sc.on("beginning"), name


def test_dr_mundo_recycelt_drei_aus_dem_abfall(cards):
    assert script_for(cards["Dr. Mundo - Expert"]).on("beginning") == [("recycle_trash", {"n": 3})]
    g, p = _spiel(cards)
    ps = g.players[p]
    abfall = [cards["Shipyard Skulker"], cards["Vanguard Sergeant"], cards["Mega-Mech"], cards["Smite"]]
    ps.trash[:] = list(abfall)
    unten = list(ps.library)
    g._phasen_ausloeser(p, "beginning")       # ohne Mundo: nichts
    assert ps.trash == abfall
    ps.base.append(Unit(cards["Dr. Mundo - Expert"], p, exhausted=False))
    g._phasen_ausloeser(p, "beginning")
    assert ps.trash == abfall[3:]
    assert set(ps.library[:3]) == set(abfall[:3]) and ps.library[3:] == unten   # unter das Deck
