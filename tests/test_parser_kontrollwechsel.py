"""L32 (127, 182, 191.2): Besitzer und Kontrolleur sind verschieden. Possession und Hostile Takeover
übernehmen eine gegnerische Einheit; verlässt sie das Spielfeld, geht die Karte zu ihrem Besitzer.
Vorher kannte die Engine nur `owner`, der Parser erkannte die Karten nicht."""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import Game, PlayCard, Rune, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


def _spiel(cards, runen):
    ds = [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]
    g = Game(ds[0], ds[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
        bf.hidden.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
        ps.hand.clear()
    p = g.active
    g.players[p].runes = [Rune(d) for d in runen for _ in range(6)]
    return g, p, 1 - p


def test_possession_uebernimmt_und_ruft_zurueck(cards):
    assert script_for(cards["Possession"]).on("resolve")
    g, p, o = _spiel(cards, ("Chaos", "Calm"))
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.players[p].hand.append(cards["Possession"])
    assert g.play_card(p, PlayCard(cards["Possession"]))
    assert ziel in g.players[p].base and ziel.owner == p and ziel.eigner == o
    g._kill(ziel)                                         # Karte geht in den Abfall des Besitzers (127)
    assert cards["Vanguard Sergeant"] in g.players[o].trash
    assert cards["Vanguard Sergeant"] not in g.players[p].trash


def test_hostile_takeover_bis_zugende(cards):
    assert script_for(cards["Hostile Takeover"]).on("resolve")
    g, p, o = _spiel(cards, ("Mind", "Order"))
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=True)
    g.battlefields[0].units.append(ziel)
    g.players[p].hand.append(cards["Hostile Takeover"])
    assert g.play_card(p, PlayCard(cards["Hostile Takeover"]))
    assert ziel.owner == p and not ziel.exhausted
    g.end_turn()
    assert ziel in g.players[o].base and ziel.owner == o and ziel.besitzer is None
