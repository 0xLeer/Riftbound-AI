"""L11 (Teil, 423.1.a): Wer abwirft, wählt die Karten selbst. Vorher warf "Each opponent discards"
eine zufällige Karte des Gegners ab; jetzt wählt der Gegner seine günstigste wie beim eigenen Abwerfen."""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Game


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def test_gegner_wirft_seine_guenstigste_karte_ab(cards):
    ds = [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]
    for seed in range(5):                       # zufallsunabhängig
        g = Game(ds[0], ds[1], seed=seed)
        p, o = 0, 1
        billig, teuer = cards["Shipyard Skulker"], cards["Mega-Mech"]
        g.players[o].hand[:] = [teuer, billig, teuer]
        g._fx_opp_discard(p, {"n": 1}, None, None)
        assert g.players[o].hand == [teuer, teuer]
        assert billig in g.players[o].trash
