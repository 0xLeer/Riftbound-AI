"""Regel-Fix L1 aus reports/regel-luecken.md (#75): Reaktionen auf Zauber (Chain).

327–340, 813: Gespielte Zauber kommen auf die Chain; vor ihrer Auflösung dürfen die Spieler reihum
REACTION-Karten spielen, aufgelöst wird von oben. 191.3.a: Ziele werden beim Spielen gewählt.
Vorher war die einzige Antwort ein Konter des Gegners; Schutz-Reaktionen gegen Entfernung außerhalb
des Showdowns waren unmöglich.
"""
import pytest

from riftbound.bots import GreedyBot
from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Game, PlayCard, Rune, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def _spiel(decks, cards):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    g.bots = [GreedyBot(), GreedyBot()]
    for bf in g.battlefields:
        bf.units.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
        ps.hand.clear()
        ps.runes = [Rune(d) for d in ("Order", "Mind", "Calm") for _ in range(4)]
    return g, g.active, 1 - g.active


def test_schutz_reaktion_rettet_vor_entfernung(cards, decks):
    g, p, o = _spiel(decks, cards)
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.players[o].hand.append(cards["Ki Barrier"])          # REACTION: verhindert Schaden
    zauber = cards["Final Spark"]                           # "Deal 8 to a unit."
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert ziel in g.battlefields[0].units                  # gerettet
    assert cards["Ki Barrier"] in g.players[o].trash


def test_ziel_bleibt_fest(cards, decks):
    # Schützt die Reaktion das Ziel, sucht sich der Zauber kein neues Ziel (191.3.a).
    g, p, o = _spiel(decks, cards)
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    andere = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.battlefields[1].units.append(andere)
    g.players[o].hand.append(cards["Ki Barrier"])
    zauber = cards["Final Spark"]                           # "Deal 8 to a unit."
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert ziel in g.battlefields[0].units                  # geschützt
    assert andere in g.battlefields[1].units and andere.damage == 0   # kein neues Ziel


def test_rueckzug_zur_basis_rettet_nicht(cards, decks):
    # Eine Einheit, die nur zur Basis geht, bleibt auf dem Spielfeld und damit legales Ziel von
    # "Kill a unit": keine Reaktion lohnt sich, der Zauber wirkt.
    g, p, o = _spiel(decks, cards)
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.players[o].hand.append(cards["Retreat"])
    zauber = cards["Vengeance"]
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert cards["Retreat"] in g.players[o].hand
    assert ziel not in g.all_units(o)


def test_ohne_reaktion_wirkt_der_zauber(cards, decks):
    g, p, o = _spiel(decks, cards)
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    zauber = cards["Final Spark"]
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert ziel not in g.battlefields[0].units
