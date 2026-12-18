"""Regel-Fix L4 aus reports/regel-luecken.md (#75): Schlachtfelder haben Fähigkeiten.

170.8–170.10: Schlachtfelder haben passive, ausgelöste und aktivierbare Fähigkeiten.
190.6.a/d: der Kontrolleur kontrolliert sie, "you" ist der Kontrolleur; 190.6.c: nennt die Fähigkeit
selbst einen Spieler ("a player"), entscheidet dieser. Vorher war Battlefield.card ohne jede Wirkung.
Umgesetzt: die häufigsten Schlachtfelder der Turnierlisten (riftbound/battlefields.py).
"""
import pytest

from riftbound import battlefields as B
from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Game, GearInst, Hide, PlayCard, Unit, gold_card


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def _spiel(decks, cards, feld):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
        bf.controller = None
    g.battlefields[0].card = cards[feld]
    return g, g.active, 1 - g.active


def test_alle_umgesetzten_namen_existieren(cards):
    for n in B.UMGESETZT:
        assert n in cards and cards[n].card_type == "Battlefield", n


def test_frozen_fortress_schadet_zu_zugbeginn(cards, decks):
    g, p, o = _spiel(decks, cards, "Frozen Fortress")
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    u.damage = 2                                            # 3 Might, 2 Schaden: stirbt am 3. Punkt
    g.battlefields[0].units.append(u)
    g.end_turn()
    u.damage = 2                                            # end_turn heilt; Schaden wieder setzen
    g.start_turn()
    assert u not in g.battlefields[0].units


def test_grove_zieht_beim_halten(cards, decks):
    g, p, o = _spiel(decks, cards, "Grove of the God-Willow")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    g.battlefields[0].controller = p
    hand = len(g.players[p].hand)
    g.players[p].runes.clear()
    B.on_hold(g, p, 0)
    assert len(g.players[p].hand) == hand + 1


def test_minefield_legt_zwei_karten_in_den_abfall(cards, decks):
    g, p, o = _spiel(decks, cards, "Minefield")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    lib, trash = len(g.players[p].library), len(g.players[p].trash)
    g._combat(p, 0)                                         # leeres Feld: Erobern
    assert g.battlefields[0].controller == p
    assert len(g.players[p].library) == lib - 2 and len(g.players[p].trash) == trash + 2


def test_forgotten_monument_kein_punkt_vor_drittem_zug(cards, decks):
    g, p, o = _spiel(decks, cards, "Forgotten Monument")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    punkte = g.players[p].points
    g._combat(p, 0)
    assert g.battlefields[0].controller == p and g.players[p].points == punkte
    g.players[p].turns = 3
    g.battlefields[0].controller = None
    g.scored_this_turn = set()
    g._combat(p, 0)
    assert g.players[p].points == punkte + 1


def test_forbidding_waste_schwaecht_allein_verteidigende(cards, decks):
    g, p, o = _spiel(decks, cards, "Forbidding Waste")
    dfn = Unit(cards["Vanguard Sergeant"], o, exhausted=False)     # 4 Might, allein: 2
    g.battlefields[0].units.append(dfn)
    assert g.combat_might(dfn, False) == 2
    assert g.combat_might(dfn, True) == 4
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], o, exhausted=False))
    assert g.combat_might(dfn, False) == 4                         # nicht mehr allein


def test_rockfall_path_verbietet_einheiten_dort(cards, decks):
    g, p, o = _spiel(decks, cards, "Rockfall Path")
    for i in (0, 1):
        g.battlefields[i].controller = p
    unit = cards["Shipyard Skulker"]
    g.players[p].hand.append(unit)
    g.can_pay = lambda *a, **k: True                               # Kosten spielen hier keine Rolle
    ziele = {a.dest for a in g.legal_actions() if isinstance(a, PlayCard) and a.card is unit}
    assert 0 not in ziele and 1 in ziele


def test_ornns_forge_erste_ausruestung_billiger(cards, decks):
    g, p, o = _spiel(decks, cards, "Ornn's Forge")
    schwert = cards["B.F. Sword"]
    normal = g.cost(p, schwert)[0]
    g.battlefields[0].controller = p
    assert g.cost(p, schwert)[0] == normal - 1
    g.players[p].gear_played = True
    assert g.cost(p, schwert)[0] == normal
    g.players[p].gear_played = False
    g.battlefields[0].controller = o                               # nur für den Kontrolleur
    assert g.cost(p, schwert)[0] == normal


def test_abandoned_hall_gibt_plus_eins_beim_zauber(cards, decks):
    g, p, o = _spiel(decks, cards, "Abandoned Hall")
    u = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    g.battlefields[0].units.append(u)
    B.on_spell(g, p)
    assert g.might(u) == 4


def test_bandle_scouts_academy_gold_beim_verdecken(cards, decks):
    g, p, o = _spiel(decks, cards, "Bandle Scouts' Academy")
    g.battlefields[0].controller = p
    hidden = next(c for c in cards.values() if "HIDDEN" in (c.text or "") and c.card_type == "Spell")
    g.players[p].hand.append(hidden)
    for r in g.players[p].runes:
        r.exhausted = False                                        # bezahlt das Verdecken (1 Power)
    vorher = sum(gi.card is gold_card() for gi in g.players[p].gear)
    g.apply(Hide(hidden, 0))
    assert g.battlefields[0].hidden.get(p) is hidden
    assert sum(gi.card is gold_card() for gi in g.players[p].gear) == vorher + 1


def test_monastery_tauscht_buff_gegen_karte(cards, decks):
    g, p, o = _spiel(decks, cards, "Monastery of Hirana")
    u = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    u.buff = 1
    g.battlefields[0].units.append(u)
    hand = len(g.players[p].hand)
    g._combat(p, 0)
    assert u.buff == 0 and len(g.players[p].hand) == hand + 1


def test_amateur_recital_schickt_gegner_zur_basis(cards, decks):
    g, p, o = _spiel(decks, cards, "Amateur Recital")
    feind = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.battlefields[1].units.append(feind)
    B.on_hold(g, p, 0)
    assert feind in g.players[o].base


# ---------- über die Engine-Haken (Review) ----------

def test_grove_ueber_zugbeginn(cards, decks):
    g, p, o = _spiel(decks, cards, "Grove of the God-Willow")
    g.end_turn()
    g.start_turn()                                          # Gegner ist dran, kein Halten von p
    g.end_turn()
    q = g.active
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], q, exhausted=False))
    g.battlefields[0].controller = q
    hand = len(g.players[q].hand)
    g.start_turn()
    assert len(g.players[q].hand) == hand + 2               # normaler Zug + Grove


def test_minefield_nicht_ohne_eroberung(cards, decks):
    g, p, o = _spiel(decks, cards, "Minefield")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    g.battlefields[0].controller = p                        # schon kontrolliert: keine Eroberung
    lib = len(g.players[p].library)
    g._combat(p, 0)
    assert len(g.players[p].library) == lib


def test_forbidding_waste_im_kampf(cards, decks):
    # 4er verteidigt allein (2 Might) gegen 3er: Verteidiger stirbt, Angreifer überlebt (2 Schaden).
    g, p, o = _spiel(decks, cards, "Forbidding Waste")
    dfn = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    att = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    g.battlefields[0].controller = o
    g.battlefields[0].units += [dfn, att]
    g._combat(p, 0)
    assert dfn not in g.battlefields[0].units and att in g.battlefields[0].units


def test_rockfall_path_sperrt_ambush_im_showdown(cards, decks):
    g, p, o = _spiel(decks, cards, "Rockfall Path")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    amb = cards["Diana - No Longer Human"]
    g.players[p].hand.append(amb)
    g.can_pay = lambda *a, **k: True
    assert not any(a.card is amb for a in g.showdown_options(p, 0))
    g.battlefields[0].card = cards["Minefield"]
    assert any(a.card is amb for a in g.showdown_options(p, 0))


def test_abandoned_hall_ueber_zauber(cards, decks):
    g, p, o = _spiel(decks, cards, "Abandoned Hall")
    u = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    g.battlefields[0].units.append(u)
    karte = cards["Disposal Order"]                         # Zauber "Draw 1"
    g.players[p].hand.append(karte)
    g._payment_plan = lambda *a, **k: []
    g._pay = lambda *a, **k: None
    assert g.play_card(p, PlayCard(karte))
    assert g.might(u) == 4


# ---------- weitere Schlachtfelder und zufällige Wahl (L33) ----------

def test_schlachtfeld_zufaellig_aus_drei(cards, decks):
    # 487.5: jeder Spieler wählt zufällig eines seiner drei Schlachtfelder.
    import copy
    a, b = copy.copy(decks[0]), copy.copy(decks[1])
    drei = [cards["Minefield"], cards["Zaun Warrens"], cards["Seat of Power"]]
    a.battlefields, a.battlefield = drei, drei[0]
    gesehen = {Game(a, b, seed=s).battlefields[0].card.name for s in range(30)}
    assert gesehen == {c.name for c in drei}


def test_seat_of_power_zieht_je_weiterem_schlachtfeld(cards, decks):
    g, p, o = _spiel(decks, cards, "Seat of Power")
    g.battlefields[1].controller = p
    g.battlefields[1].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    hand = len(g.players[p].hand)
    g._combat(p, 0)
    assert len(g.players[p].hand) == hand + 1


def test_targons_peak_macht_runen_am_zugende_bereit(cards, decks):
    g, p, o = _spiel(decks, cards, "Targon's Peak")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    for r in g.players[p].runes:
        r.exhausted = True
    g._combat(p, 0)
    g.end_turn()
    assert sum(not r.exhausted for r in g.players[p].runes) == min(2, len(g.players[p].runes))


def test_trifarian_war_camp_plus_eins(cards, decks):
    g, p, o = _spiel(decks, cards, "Trifarian War Camp")
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    g.battlefields[0].units.append(u)
    assert g.might(u) == 4


def test_vilemaws_lair_kein_rueckzug_windswept_ganking(cards, decks):
    g, p, o = _spiel(decks, cards, "Vilemaw's Lair")
    u = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    g.battlefields[0].units.append(u)
    moves = [a for a in g.legal_actions() if type(a).__name__ == "Move" and u.uid in a.unit_ids]
    assert not any(a.dst == -1 for a in moves)
    g.battlefields[0].card = cards["Windswept Hillock"]
    moves = [a for a in g.legal_actions() if type(a).__name__ == "Move" and u.uid in a.unit_ids]
    assert any(a.dst == 1 for a in moves) and any(a.dst == -1 for a in moves)


def test_fortified_position_schild_fuer_verteidiger(cards, decks):
    # 3er verteidigt gegen 4er: mit SHIELD 2 hat er 5 Might und überlebt.
    g, p, o = _spiel(decks, cards, "Fortified Position")
    dfn = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    att = Unit(cards["Vanguard Sergeant"], p, exhausted=False)
    g.battlefields[0].controller = o
    g.battlefields[0].units += [dfn, att]
    g.bots = [None, None]
    g._showdown(p, 0)
    assert dfn in g.battlefields[0].units and att not in g.battlefields[0].units
    assert dfn.temp_kw.get("SHIELD", 0) == 0              # "this combat": danach wieder weg (468.7.c)


def test_fortified_position_schild_waechst_nicht(cards, decks):
    # zweiter Angriff im selben Zug: wieder genau SHIELD 2, nicht 4
    g, p, o = _spiel(decks, cards, "Fortified Position")
    dfn = Unit(cards["Mega-Mech"], o, exhausted=False)
    g.battlefields[0].controller = o
    g.bots = [None, None]
    for _ in range(2):
        g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
        if dfn not in g.battlefields[0].units:
            g.battlefields[0].units.append(dfn)
        gesehen = []
        alt = g._combat
        g._combat = lambda a, i, _alt=alt, **k: (gesehen.append(dfn.temp_kw.get("SHIELD", 0)), _alt(a, i, **k))
        g._showdown(p, 0)
        g._combat = alt
        assert gesehen == [2]


def test_sunken_temple_zieht_mit_mighty(cards, decks):
    from riftbound.engine import Rune
    g, p, o = _spiel(decks, cards, "Sunken Temple")
    g.players[p].runes = [Rune("Fury")]
    g.battlefields[0].units.append(Unit(cards["Mega-Mech"], p, exhausted=False))   # 8 Might
    hand = len(g.players[p].hand)
    g._combat(p, 0)
    assert len(g.players[p].hand) == hand + 1 and g.players[p].runes[0].exhausted


def test_sunken_temple_ohne_mighty_nichts(cards, decks):
    g, p, o = _spiel(decks, cards, "Sunken Temple")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    hand = len(g.players[p].hand)
    g._combat(p, 0)
    assert len(g.players[p].hand) == hand


def test_zaun_warrens_abwerfen_und_ziehen(cards, decks):
    g, p, o = _spiel(decks, cards, "Zaun Warrens")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    hand, abfall = len(g.players[p].hand), len(g.players[p].trash)
    g._combat(p, 0)
    assert len(g.players[p].hand) == hand and len(g.players[p].trash) == abfall + 1


def test_ruined_monastery_rune_gegen_karte(cards, decks):
    g, p, o = _spiel(decks, cards, "Ruined Monastery")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    ps = g.players[p]
    hand, runen = len(ps.hand), len(ps.runes)
    assert hand >= 2 and ps.rune_deck
    g._combat(p, 0)
    assert len(ps.hand) == hand - 1 and len(ps.runes) == runen + 1 and ps.runes[-1].exhausted


def test_startipped_peak_rune_beim_halten(cards, decks):
    g, p, o = _spiel(decks, cards, "Startipped Peak")
    ps = g.players[p]
    runen = len(ps.runes)
    B.on_hold(g, p, 0)
    assert len(ps.runes) == runen + 1 and ps.runes[-1].exhausted


def test_sigil_of_the_storm_recycelt_rune(cards, decks):
    g, p, o = _spiel(decks, cards, "Sigil of the Storm")
    g.battlefields[0].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    runen = len(g.players[p].runes)
    g._combat(p, 0)
    assert len(g.players[p].runes) == runen - 1
