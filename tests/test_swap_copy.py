"""#7 Tausch- und Kopiereffekte: Switcheroo, Tideturner, Mirror Image."""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import Game, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def _card(cards, name):
    return next(c for c in cards.values() if c.name == name)


@pytest.fixture()
def game(cards):
    legs = legends(cards)
    g = Game(auto_deck(cards, legs[0]), auto_deck(cards, legs[1]), seed=1)
    g.active = 0
    return g


def test_parsed(cards):
    assert script_for(_card(cards, "Switcheroo")).on("resolve") == [("swap_might", {})]
    assert script_for(_card(cards, "Tideturner")).on("play") == [("swap_places", {})]
    assert script_for(_card(cards, "Mirror Image")).on("resolve") == [("mirror", {})]


def test_switcheroo_swaps_weakest_mine_with_strongest_enemy(cards, game):
    small = Unit(_card(cards, "Tideturner"), 0)                 # 2 Might
    big = Unit(_card(cards, "Ferrous Forerunner"), 1)           # 6 Might
    game.battlefields[0].units += [small, big]
    game._fx_swap_might(0, {}, 0, None)
    assert game.might(small) == 6 and game.might(big) == 2


def test_switcheroo_does_nothing_when_swap_would_hurt(cards, game):
    big = Unit(_card(cards, "Ferrous Forerunner"), 0)
    small = Unit(_card(cards, "Tideturner"), 1)
    game.battlefields[0].units += [big, small]
    game._fx_swap_might(0, {}, 0, None)
    assert game.might(big) == 6 and game.might(small) == 2


def test_tideturner_at_battlefield_swaps_in_stronger_base_unit(cards, game):
    tide = Unit(_card(cards, "Tideturner"), 0)
    big = Unit(_card(cards, "Ferrous Forerunner"), 0)
    game.battlefields[1].units.append(tide)
    game.players[0].base.append(big)
    game._fx_swap_places(0, {}, 1, tide)
    assert big in game.battlefields[1].units and tide in game.players[0].base


def test_mirror_image_copies_strongest_unit_ready_and_temporary(cards, game):
    game.players[1].base.append(Unit(_card(cards, "Ferrous Forerunner"), 1))
    game._fx_mirror(0, {}, None, None)
    copy = game.players[0].base[-1]
    assert copy.card.name == "Ferrous Forerunner" and copy.owner == 0
    assert not copy.exhausted and copy.temporary and copy.token
