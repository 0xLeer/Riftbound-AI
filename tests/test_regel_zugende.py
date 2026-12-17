"""Regel-Fix L9 aus reports/regel-luecken.md (#74): kein Spielfenster am Zugende.

316.5.b: Im Neutral Open der Main Phase hat nur der aktive Spieler das Recht, Zauber zu spielen.
335: Ohne offene Aufgaben, Chain und Showdown geht es außerhalb der Main Phase direkt weiter; der
nicht aktive Spieler erhält am Zugende keine Priorität. Vorher durfte er bis zu 3 REACTION-Zauber
(Ziehen, Kanalisieren, Token) spielen.
"""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Game, PlayCard


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


class _Bot:
    """Würde am Zugende jede angebotene Karte spielen und zählt, wie oft er gefragt wird."""
    def __init__(self, card):
        self.card, self.gefragt = card, 0

    def end_of_turn(self, game, p, options):
        self.gefragt += 1
        return PlayCard(self.card)


def test_kein_fenster_fuer_den_nicht_aktiven_spieler(cards, decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    o = 1 - g.active
    karte = cards["Disposal Order"]                     # REACTION, "Draw 1"
    g.players[o].hand.append(karte)
    bots = [_Bot(karte), _Bot(karte)]
    g.bots = bots
    gespielt = []
    g.play_card = lambda p, a, **k: gespielt.append((p, a.card.name)) or True
    hand = len(g.players[o].hand)
    g.end_turn()
    assert bots[o].gefragt == 0 and gespielt == []
    assert len(g.players[o].hand) == hand
