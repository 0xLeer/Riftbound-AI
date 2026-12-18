"""Regel-Fix L1 aus reports/regel-luecken.md (#77): Reaktionen auf Zauber (Chain).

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


# ---------- Ergänzungen aus dem Review ----------

def test_auslöser_waehrend_der_aufloesung_waehlen_frei(cards, decks):
    # Feste Ziele gelten nur für den Zauber selbst; DEATHKNELL einer getöteten Einheit wählt frei.
    g, p, o = _spiel(decks, cards)
    rex = Unit(cards["Ruined Rex"], o, exhausted=False)    # DEATHKNELL: Deal 4 to an enemy unit
    opfer = Unit(cards["Vanguard Sergeant"], p, exhausted=False)
    g.battlefields[0].units += [rex, opfer]
    g._locked, g._lock_src = {rex.uid}, cards["Final Spark"]
    g._kill(rex)
    assert opfer not in g.battlefields[0].units


def test_vorher_betaeubte_einheit_wird_kein_neues_ziel(cards, decks):
    g, p, o = _spiel(decks, cards)
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    betaeubt = Unit(cards["Shipyard Skulker"], o, exhausted=False, stunned=True)
    g.battlefields[0].units.append(ziel)
    g.battlefields[1].units.append(betaeubt)
    g.players[o].hand.append(cards["Ki Barrier"])
    zauber = cards["Final Spark"]
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert ziel in g.battlefields[0].units
    assert betaeubt in g.battlefields[1].units and betaeubt.damage == 0


def test_zaubernder_kontert_die_reaktion(cards, decks):
    g, p, o = _spiel(decks, cards)
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.players[o].hand.append(cards["Ki Barrier"])
    g.players[p].hand.append(cards["Defy"])                 # Konter bis 4 Energie / 1 Power
    zauber = cards["Final Spark"]
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert cards["Defy"] in g.players[p].trash
    assert ziel not in g.battlefields[0].units              # Reaktion gekontert, Zauber wirkt


def test_ohne_passende_reaktion_unveraendert(cards, decks):
    # Ohne mögliche Antwort darf das Fenster nichts ändern (gleiches Ergebnis, gleicher Zufall).
    ergebnisse = []
    for mit_bots in (False, True):
        g, p, o = _spiel(decks, cards)
        if not mit_bots:
            g.bots = [None, None]
        g.battlefields[0].units.append(Unit(cards["Vanguard Sergeant"], o, exhausted=False))
        g.players[o].base.append(Unit(cards["Shipyard Skulker"], o, exhausted=False))
        zauber = cards["Final Spark"]
        g.players[p].hand.append(zauber)
        g.play_card(p, PlayCard(zauber))
        ergebnisse.append(([(u.card.name, u.damage) for u in g.all_units(o)], g.rng.getstate()))
    assert ergebnisse[0] == ergebnisse[1]
