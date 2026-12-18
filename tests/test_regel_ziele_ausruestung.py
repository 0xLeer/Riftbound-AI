"""Regel-Fixes aus der Lückenliste (reports/regel-luecken.md, #70).

L6: Verlässt eine Einheit das Spielfeld, lösen sich angehängte Karten und bleiben im Spiel (719.5);
    lose Ausrüstung an einem Schlachtfeld wird im nächsten Cleanup zur Basis zurückgerufen (459.1),
    ohne ihren Zustand zu ändern (460). Vorher landete sie im Abfall.
L3: Der Spieler wählt die Ziele (191.3.a); "a unit" ist nicht auf Schlachtfelder beschränkt, Einheiten
    in der Basis sind legale Ziele. Texte mit "at a battlefield", "here" oder "there" bleiben auf
    Schlachtfelder beschränkt, "in a base" trifft nur die Basis.
"""
import pytest

from riftbound.cards import load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import Game, GearInst, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def _spiel(decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
    return g, g.active, 1 - g.active


def _mit_schwert(cards, owner, exhausted=True):
    u = Unit(cards["Shipyard Skulker"], owner, exhausted=False)
    schwert = GearInst(cards["B.F. Sword"], exhausted=exhausted)
    u.gear.append(schwert)
    return u, schwert


# ---------- L6: Ausrüstung bleibt beim Verlassen des Spielfelds ----------

def test_ausruestung_bleibt_beim_tod_im_kampf(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    dfn, schwert = _mit_schwert(cards, o)                  # 3 + 3 = 6 Might
    att = Unit(cards["Mega-Mech"], p, exhausted=False)     # 8 Might
    bf.units += [dfn, att]
    g._combat(p, 0)
    assert dfn not in bf.units
    assert schwert in g.players[o].gear                     # 719.5: bleibt im Spiel
    assert schwert.loc == -1                                # 459.1: zur Basis zurückgerufen
    assert schwert.exhausted                                # 460: Zustand bleibt
    assert cards["B.F. Sword"] not in g.players[o].trash


def test_ausruestung_bleibt_beim_tod_in_der_basis_bereit(cards, decks):
    g, p, o = _spiel(decks)
    u, schwert = _mit_schwert(cards, o, exhausted=False)
    g.players[o].base.append(u)
    g._kill(u)
    assert u not in g.players[o].base
    assert schwert in g.players[o].gear and not schwert.exhausted
    assert cards["Shipyard Skulker"] in g.players[o].trash
    assert cards["B.F. Sword"] not in g.players[o].trash


@pytest.mark.parametrize("art", ["bounce", "banish", "tuck"])
def test_ausruestung_bleibt_bei_entfernung(cards, decks, art):
    g, p, o = _spiel(decks)
    u, schwert = _mit_schwert(cards, o)
    g.battlefields[0].units.append(u)
    getattr(g, f"_fx_{art}")(p, {}, None, None)
    assert u not in g.battlefields[0].units
    assert schwert in g.players[o].gear and schwert.loc == -1
    assert cards["B.F. Sword"] not in g.players[o].trash


def test_blink_behaelt_zustand_der_ausruestung(cards, decks):
    g, p, o = _spiel(decks)
    u, schwert = _mit_schwert(cards, p, exhausted=False)
    u.damage = 1                                   # Blink-Kandidat: beschädigte eigene Einheit
    g.players[p].base.append(u)
    g._fx_blink(p, {"where": "base"}, None, None)
    assert schwert in g.players[p].gear and not schwert.exhausted   # vorher zwangsweise erschöpft


# ---------- L3: Ziele in der Basis ----------

def test_parser_ortsangaben(cards):
    assert script_for(cards["Vengeance"]).on("resolve") == [("kill", {})]                    # "Kill a unit."
    assert script_for(cards["Blast of Power"]).on("resolve") == [("kill", {"bf_only": True})]
    assert script_for(cards["Smite"]).on("resolve")[0][1].get("bf_only") is True            # "at a battlefield"
    assert script_for(cards["Recurve Bow"]).on("attack")[0][1].get("bf_only") is True       # "... here"
    assert script_for(cards["Rocket Barrage"]).on("resolve")[0][1].get("base_only") is True  # "in a base"
    assert "bf_only" not in script_for(cards["Final Spark"]).on("resolve")[0][1]            # "Deal 8 to a unit."


def test_schaden_trifft_einheit_in_der_basis(cards, decks):
    g, p, o = _spiel(decks)
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    g.players[o].base.append(u)
    g._fx_damage(p, {"n": 3, "count": 1, "who": "enemy"}, None, None)
    assert u not in g.players[o].base and cards["Shipyard Skulker"] in g.players[o].trash


def test_kill_trifft_einheit_in_der_basis(cards, decks):
    g, p, o = _spiel(decks)
    u = Unit(cards["Mega-Mech"], o, exhausted=False)
    g.players[o].base.append(u)
    g._fx_kill(p, {}, None, None)
    assert u not in g.players[o].base


def test_at_a_battlefield_bleibt_beschraenkt(cards, decks):
    g, p, o = _spiel(decks)
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    g.players[o].base.append(u)
    g._fx_damage(p, {"n": 3, "count": 1, "who": "enemy", "bf_only": True}, None, None)
    g._fx_kill(p, {"bf_only": True}, None, None)
    assert u in g.players[o].base and u.damage == 0


def test_schlachtfeld_zuerst_dann_basis(cards, decks):
    # Zielwahl-Heuristik unverändert (L11): ohne Ortsangabe zuerst Schlachtfeld-Einheiten.
    g, p, o = _spiel(decks)
    basis = Unit(cards["Mega-Mech"], o, exhausted=False)
    feld = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    g.players[o].base.append(basis)
    g.battlefields[0].units.append(feld)
    g._fx_kill(p, {}, None, None)
    assert feld not in g.battlefields[0].units and basis in g.players[o].base


def test_in_a_base_trifft_nur_die_basis(cards, decks):
    g, p, o = _spiel(decks)
    basis = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    feld = Unit(cards["Vanguard Sergeant"], o, exhausted=False)
    g.players[o].base.append(basis)
    g.battlefields[0].units.append(feld)
    g._fx_damage(p, {"n": 4, "count": 1, "who": "enemy", "base_only": True}, None, None)
    assert basis not in g.players[o].base and feld.damage == 0


def test_entfernung_wird_gegen_basis_angeboten(cards, decks):
    g, p, o = _spiel(decks)
    g.players[o].base.append(Unit(cards["Shipyard Skulker"], o, exhausted=False))
    assert g._spell_has_use(p, cards["Vengeance"], None)            # "Kill a unit."
    assert not g._spell_has_use(p, cards["Blast of Power"], None)   # "Kill a unit at a battlefield."


# ---------- Ergänzungen aus dem Review ----------

def test_deploy_ausruestung_bleibt_am_schlachtfeld(cards, decks):
    # 459.1 gilt nur für Ausrüstung ohne DEPLOY; DEPLOY-Ausrüstung bleibt am Schlachtfeld.
    g, p, o = _spiel(decks)
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    banner = GearInst(cards["Banner of Conquest"])
    u.gear.append(banner)
    g.battlefields[1].units.append(u)
    g._kill(u)
    assert banner in g.players[o].gear and banner.loc == 1


def test_death_shield_rettet_und_uebrige_ausruestung_bleibt_angelegt(cards, decks):
    g, p, o = _spiel(decks)
    u, schwert = _mit_schwert(cards, o)
    engel = GearInst(cards["Guardian Angel"])
    u.gear.append(engel)
    g.battlefields[0].units.append(u)
    g._kill(u)
    assert u in g.players[o].base and u.gear == [schwert]
    assert cards["Guardian Angel"] in g.players[o].trash


def test_return_self_laesst_ausruestung_zurueck(cards, decks):
    g, p, o = _spiel(decks)
    u, schwert = _mit_schwert(cards, p)
    g.battlefields[0].units.append(u)
    g._fx_return_self(p, {}, None, u)
    assert cards["Shipyard Skulker"] in g.players[p].hand
    assert schwert in g.players[p].gear and cards["B.F. Sword"] not in g.players[p].hand


def test_deathknell_der_ausruestung_wirkt_beim_tod_der_einheit(cards, decks):
    # Effekttext der Ausrüstung gilt für die ausgerüstete Einheit (136); die Ausrüstung selbst bleibt.
    g, p, o = _spiel(decks)
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    schere = GearInst(cards["Sacred Shears"])
    u.gear.append(schere)
    g.players[o].base.append(u)
    hand = len(g.players[o].hand)
    g._kill(u)
    assert len(g.players[o].hand) == hand + 1
    assert schere in g.players[o].gear


def test_loesen_loest_keine_verlassen_effekte_aus(cards, decks):
    # 719.5: die Ausrüstung bleibt im Spiel, "When this leaves the board" darf nicht feuern.
    g, p, o = _spiel(decks)
    u = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    truhe = GearInst(cards["Treasure Trove"])
    u.gear.append(truhe)
    g.battlefields[0].units.append(u)
    hand = len(g.players[o].hand)
    g._fx_bounce(p, {}, None, None)
    assert truhe in g.players[o].gear
    assert len(g.players[o].hand) == hand + 1          # nur die Einheit, kein "draw 1" der Truhe


def test_there_im_treffer_bindet_an_schlachtfeld(cards):
    # "return an enemy unit there to its owner's hand" (Regex-Parser; die Karte selbst kommt seit #86 aus
    # data/effekte/rad.json, wo die Bedingung "4 or more units there" als nicht ausdrückbar steht)
    from riftbound.effects import _script_regex
    assert _script_regex(cards["Bedeviling Stranger"]).on("play")[0][1].get("bf_only") is True


def test_angebot_beachtet_might_grenze_in_der_basis(cards, decks):
    g, p, o = _spiel(decks)
    g.players[o].base.append(Unit(cards["Mega-Mech"], o, exhausted=False))      # 8 Might
    assert not g._spell_has_use(p, cards["Lacerate"], None)                       # kill bis 3 Might
    assert g._spell_has_use(p, cards["Vengeance"], None)
