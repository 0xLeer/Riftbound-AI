"""Regel-Fix L1 Rest (#82): volle Chain mit Priorität.

327–340: Zauber und aktivierte Fähigkeiten kommen auf die Chain. Vor der Auflösung bekommt der Gegner
Priorität (337.4, 339) und darf eine REACTION spielen, die zuerst auflöst (340.1); auf diese darf
wieder der andere Spieler antworten. Einheiten und Ausrüstung lösen sofort auf (337.2).
Vorher gab es nur ein Fenster für Schutz gegen Entfernungszauber außerhalb des Showdowns (#77).
"""
import pytest

from riftbound.bots import GreedyBot
from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Activate, Game, GearInst, PlayCard, Rune, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def _spiel(decks, runen_p, runen_o):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    g.bots = [GreedyBot(), GreedyBot()]
    for bf in g.battlefields:
        bf.units.clear()
        bf.hidden.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
        ps.hand.clear()
    p, o = g.active, 1 - g.active
    g.players[p].runes = [Rune(d) for d in runen_p for _ in range(4)]
    g.players[o].runes = [Rune(d) for d in runen_o for _ in range(4)]
    return g, p, o


def test_entfernung_vor_dem_pump(cards, decks):
    # 340.1: Die Antwort löst zuerst auf. Shakedown (6 Schaden) tötet die 4-Might-Einheit nur vor dem
    # +3-Pump; danach (7 Might) nicht mehr. Der Pump verfällt, weil sein Ziel weg ist (191.3.a).
    g, p, o = _spiel(decks, ("Body", "Calm", "Order"), ("Fury", "Calm", "Order"))
    meine = Unit(cards["Vanguard Sergeant"], p, exhausted=False)
    g.battlefields[0].units.append(meine)
    g.players[o].hand.append(cards["Shakedown"])
    pump = cards["Grim Resolve"]
    g.players[p].hand.append(pump)
    assert g.play_card(p, PlayCard(pump))
    assert cards["Shakedown"] in g.players[o].trash
    assert meine not in g.all_units(p)


def test_pump_ohne_antwort_bleibt_bei_seinem_ziel(cards, decks):
    # Ohne Antwort ändert die Chain nichts: der Pump wirkt auf die gewählte Einheit.
    g, p, o = _spiel(decks, ("Body", "Calm", "Order"), ("Fury", "Calm", "Order"))
    meine = Unit(cards["Vanguard Sergeant"], p, exhausted=False)
    g.battlefields[0].units.append(meine)
    pump = cards["Grim Resolve"]
    g.players[p].hand.append(pump)
    assert g.play_card(p, PlayCard(pump))
    assert meine.temp == 3


def test_zweite_stufe_antwort_auf_die_antwort(cards, decks):
    # 340.4/339: Auf die Schutz-Reaktion (Ki Barrier) bekommt der Zaubernde wieder Priorität und tötet
    # die Einheit mit Shakedown, bevor der Schutz auflöst. Danach verfällt Smite (Ziel weg).
    g, p, o = _spiel(decks, ("Fury", "Calm", "Order"), ("Order", "Calm", "Mind"))
    ziel = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.players[o].hand.append(cards["Ki Barrier"])
    g.players[p].hand.append(cards["Shakedown"])
    smite = cards["Smite"]
    g.players[p].hand.append(smite)
    assert g.play_card(p, PlayCard(smite))
    assert cards["Ki Barrier"] in g.players[o].trash
    assert cards["Shakedown"] in g.players[p].trash
    assert ziel not in g.all_units(o)


def test_chain_auch_im_showdown(cards, decks):
    # 335.1/338: Auch im Showdown kommen Zauber auf die Chain; der Gegner darf vor der Auflösung schützen.
    g, p, o = _spiel(decks, ("Mind", "Order", "Calm"), ("Order", "Calm", "Mind"))
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units += [ziel, Unit(cards["Shipyard Skulker"], p, exhausted=False)]
    g.players[o].hand.append(cards["Ki Barrier"])
    zauber = cards["Final Spark"]                         # "Deal 8 to a unit."
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber), combat_bf=0)
    assert ziel in g.battlefields[0].units
    assert cards["Ki Barrier"] in g.players[o].trash


def test_aktivierte_faehigkeit_kommt_auf_die_chain(cards, decks):
    # 328.1, 338.1.a: Fähigkeiten werden wie Zauber gespielt; Schutz vor der Auflösung ist möglich.
    g, p, o = _spiel(decks, ("Fury", "Calm", "Order"), ("Order", "Calm", "Mind"))
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False, damage=2)   # 2 Schaden mehr töten
    g.battlefields[0].units.append(ziel)
    g.players[o].hand.append(cards["Ki Barrier"])
    ballista = GearInst(cards["Iron Ballista"], exhausted=False)
    g.players[p].gear.append(ballista)
    akt = next(a for a in g.ability_actions(p, None) if isinstance(a, Activate))
    assert g.activate(p, akt)
    assert ziel in g.battlefields[0].units
    assert cards["Ki Barrier"] in g.players[o].trash


def test_einheiten_loesen_sofort_auf(cards, decks):
    # 337.2: Einheiten öffnen kein Reaktionsfenster; Shakedown bleibt auf der Hand.
    g, p, o = _spiel(decks, ("Order", "Calm", "Mind"), ("Fury", "Calm", "Order"))
    g.players[o].hand.append(cards["Shakedown"])
    einheit = cards["Vanguard Sergeant"]
    g.players[p].hand.append(einheit)
    assert g.play_card(p, PlayCard(einheit))
    assert cards["Shakedown"] in g.players[o].hand


# ---------- Ergänzungen aus dem Review ----------

def test_quelle_bleibt_festes_ziel_nach_schutz(cards, decks):
    # "Deal damage equal to its Might": die eigene Quelle ändert sich nicht, bleibt aber gewählt (191.3.a).
    # Ki Barrier rettet das Ziel, der Zauber wirkt aber weiter mit der Quelle (Schaden wird gerechnet).
    g, p, o = _spiel(decks, ("Body", "Calm", "Mind"), ("Order", "Calm", "Mind"))
    g.battlefields[0].units.append(Unit(cards["Mega-Mech"], p, exhausted=False))        # 8 Might
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[1].units.append(ziel)
    g.players[o].hand.append(cards["Ki Barrier"])
    zauber = cards["Strike Down"]
    g.players[p].hand.append(zauber)
    assert g.play_card(p, PlayCard(zauber))
    assert cards["Ki Barrier"] in g.players[o].trash
    assert ziel in g.battlefields[1].units and ziel.damage > 0


def test_keine_stoerung_wenn_entfernung_auch_danach_toetet(cards, decks):
    # Shakedown (6) tötet den Skulker (3 + 3 = 6) auch nach dem Pump: kein Grund, vorher zu antworten.
    g, p, o = _spiel(decks, ("Body", "Calm", "Order"), ("Fury", "Calm", "Order"))
    meine = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    g.battlefields[0].units.append(meine)
    g.players[o].hand.append(cards["Shakedown"])
    pump = cards["Grim Resolve"]
    g.players[p].hand.append(pump)
    assert g.play_card(p, PlayCard(pump))
    assert cards["Shakedown"] in g.players[o].hand
    assert meine.temp == 3


def test_keine_stoerung_wenn_entfernung_nie_toetet(cards, decks):
    # Mega-Mech (8 Might) stirbt an 6 Schaden weder vor noch nach dem Pump.
    g, p, o = _spiel(decks, ("Body", "Calm", "Order"), ("Fury", "Calm", "Order"))
    meine = Unit(cards["Mega-Mech"], p, exhausted=False)
    g.battlefields[0].units.append(meine)
    g.players[o].hand.append(cards["Shakedown"])
    pump = cards["Grim Resolve"]
    g.players[p].hand.append(pump)
    assert g.play_card(p, PlayCard(pump))
    assert cards["Shakedown"] in g.players[o].hand


def test_tiefengrenze_der_chain(cards, decks):
    # Schutzgrenze: ab MAX_KETTE offenen Stufen wird kein weiteres Fenster geöffnet.
    g, p, o = _spiel(decks, ("Mind", "Order", "Calm"), ("Order", "Calm", "Mind"))
    ziel = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[0].units.append(ziel)
    g.players[o].hand.append(cards["Ki Barrier"])
    zauber = cards["Final Spark"]
    g.players[p].hand.append(zauber)
    g._kette = g.MAX_KETTE
    assert g.play_card(p, PlayCard(zauber))
    assert cards["Ki Barrier"] in g.players[o].hand
    assert ziel not in g.all_units(o)
