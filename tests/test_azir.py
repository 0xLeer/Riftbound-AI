"""#5 Azir: Sand-Soldaten mit WEAPONMASTER, Arise! zählt Ausrüstung."""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import SAND_SOLDIER, Game, GearInst, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def _card(cards, name):
    return next(c for c in cards.values() if c.name == name)


@pytest.fixture()
def game(cards):
    legs = legends(cards)
    azir = next(l for l in legs if l.name.startswith("Azir - Emperor"))
    other = next(l for l in legs if l.name.startswith("Sett"))
    g = Game(auto_deck(cards, azir), auto_deck(cards, other), seed=1)
    g.start_turn()
    g.active = 0
    assert g.legends[0].is_("azir")
    return g


def test_arise_parsed(cards):
    effs = script_for(_card(cards, "Arise!")).on("resolve")
    assert effs[0][0] == "tokens" and effs[0][1]["sand"] and effs[0][1]["per"] == "equipment"
    assert effs[1] == ("ready_tokens", {"n": 2})


def test_arise_one_soldier_per_equipment_two_ready(cards, game):
    p = game.active
    holder = Unit(_card(cards, "Scuttle Crab"), p)
    game.players[p].base.append(holder)
    sword = _card(cards, "B.F. Sword")
    holder.gear += [GearInst(sword), GearInst(sword), GearInst(sword)]
    game._resolve(p, script_for(_card(cards, "Arise!")).on("resolve"), source=None, combat_bf=None)
    soldiers = [u for u in game.players[p].base if u.card.name == SAND_SOLDIER]
    assert len(soldiers) == 3
    assert sum(not u.exhausted for u in soldiers) == 2


def test_weaponmaster_takes_loose_gear_first(cards, game):
    p = game.active
    sword = GearInst(_card(cards, "B.F. Sword"))
    game.players[p].gear.append(sword)
    game._fx_tokens(p, {"count": 1, "might": 2, "ready": False, "sand": True}, None, None)
    soldier = game.players[p].base[-1]
    assert soldier.card.name == SAND_SOLDIER and sword in soldier.gear
    assert sword not in game.players[p].gear
    assert game.might(soldier) == 2 + sword.might


def test_weaponmaster_only_moves_from_units_with_two_gear(cards, game):
    p = game.active
    holder = Unit(_card(cards, "Scuttle Crab"), p)
    game.players[p].base.append(holder)
    holder.gear.append(GearInst(_card(cards, "B.F. Sword")))
    game._fx_tokens(p, {"count": 1, "might": 2, "ready": False, "sand": True}, None, None)
    assert len(holder.gear) == 1 and not game.players[p].base[-1].gear
