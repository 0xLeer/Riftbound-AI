"""Kleine Regel-Fixes aus der Lückenliste (reports/regel-luecken.md, L13 und L15-L21).

L13: Aus Hidden gespielt ignoriert die Grundkosten ganz, Energie und Power (811.1.b).
L15: Der Combat Cleanup heilt alle Einheiten, nicht nur die am Kampf-Schlachtfeld (468.1.a.1).
L16: Verschwindet eine Seite schon im Showdown, gibt es trotzdem ein Kampfergebnis (468.3.a).
L17: Erobern/Halten löst nur beim Werten aus, also höchstens einmal je Zug und Schlachtfeld (473.2.c, 468.5.d).
L18: "In diesem Zug gespielt" gilt für beide Spieler, Konter sind gespielte Karten (812.1.c).
L19: Verdeckte Karten sind erst ab dem Folgezug spielbar, auch im Showdown (811.1.b).
L20: Während eines Showdowns ändert sich die Kontrolle nicht (190.4.b, 323.5).
L21: Bei leerem Deck und leerem Abfall wiederholt sich der Burn Out (432.3).
"""
import pytest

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


def _spiel(decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    for bf in g.battlefields:
        bf.units.clear()
        bf.hidden.clear()
        bf.controller = None
    for ps in g.players:
        ps.base.clear()
        ps.gear.clear()
        ps.hand.clear()
        ps.runes = []
    g.bots = [None, None]
    return g, g.active, 1 - g.active


# ---------- L13 ----------

def test_hidden_ohne_power_kosten(cards, decks):
    g, p, o = _spiel(decks)
    fae = cards["Blastcone Fae"]                     # 2 Energie + 1 Power
    bf = g.battlefields[0]
    bf.controller = p
    bf.units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    bf.hidden[p] = fae
    bf.hidden_turn[p] = g.turn - 1
    assert any(isinstance(a, PlayCard) and a.from_hidden for a in g.legal_actions())
    assert g.play_card(p, PlayCard(fae, dest=0, from_hidden=True))
    assert any(u.card is fae for u in bf.units)


# ---------- L15 ----------

def test_kampf_heilt_alle_einheiten(cards, decks):
    g, p, o = _spiel(decks)
    woanders = Unit(cards["Mega-Mech"], o, exhausted=False)
    woanders.damage = 2
    g.players[o].base.append(woanders)
    bf = g.battlefields[0]
    bf.controller = o
    bf.units += [Unit(cards["Shipyard Skulker"], p, exhausted=False),
                 Unit(cards["Shipyard Skulker"], o, exhausted=False)]
    g._showdown(p, 0)
    assert woanders.damage == 0


# ---------- L16 ----------

def test_sieg_wenn_verteidiger_im_showdown_verschwindet(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    enforcer = Unit(cards["Corrupt Enforcer"], p, exhausted=False)    # "win a combat": ziehe 1
    opfer = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    bf.units += [enforcer, opfer]
    g.players[p].library = [cards["Shipyard Skulker"]] * 5

    class Entferner:                                  # tötet den Verteidiger im Showdown
        def showdown(self, game, q, i, options):
            if opfer in bf.units:
                game._kill(opfer)
            return None

    g.bots = [Entferner(), Entferner()]
    hand = len(g.players[p].hand)
    g._showdown(p, 0)
    assert bf.controller == p
    assert len(g.players[p].hand) == hand + 1       # win_combat hat ausgelöst


# ---------- L17 ----------

def test_erobern_nur_einmal_je_zug(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    g.scored_this_turn.add(0)                         # in diesem Zug schon gewertet
    poro = Unit(cards["Plundering Poro"], p, exhausted=False)      # Conquer: Gold-Token
    bf.units.append(poro)
    g._showdown(p, 0)
    assert bf.controller == p
    assert not g.players[p].gear                      # kein Conquer-Auslöser ohne Wertung (473.2.c)


def test_erobern_mit_wertung_loest_aus(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.units.append(Unit(cards["Plundering Poro"], p, exhausted=False))
    g._showdown(p, 0)
    assert bf.controller == p and g.players[p].gear


# ---------- L18 ----------

def test_gespielte_karten_beider_spieler_zuruecksetzen(cards, decks):
    g, p, o = _spiel(decks)
    g.players[o].cards_played = 3                     # im letzten Zug (z. B. im Showdown) gespielt
    g.players[o].played_to_bf = True
    g.start_turn()
    assert g.players[o].cards_played == 0 and not g.players[o].played_to_bf


def test_konter_zaehlt_als_gespielte_karte(cards, decks):
    from riftbound.bots import GreedyBot
    g, p, o = _spiel(decks)
    g.players[o].runes = [Rune(d) for d in ("Mind", "Calm", "Order", "Chaos", "Fury", "Body") for _ in range(2)]
    g.players[o].hand.append(cards["Defy"])
    g.bots = [GreedyBot(), GreedyBot()]
    assert g._offer_counter(o, p, cards["Frigid Touch"])
    assert g.players[o].cards_played == 1


# ---------- L19 ----------

def test_hidden_im_showdown_nicht_im_selben_zug(cards, decks):
    g, p, o = _spiel(decks)
    g.players[p].runes = [Rune("Mind") for _ in range(4)]
    bf = g.battlefields[0]
    bf.controller = p
    bf.units += [Unit(cards["Shipyard Skulker"], p, exhausted=False),
                 Unit(cards["Shipyard Skulker"], o, exhausted=False)]
    bf.hidden[p] = cards["Blastcone Fae"]
    bf.hidden_turn[p] = g.turn
    assert not any(getattr(a, "from_hidden", False) for a in g.showdown_options(p, 0))
    bf.hidden_turn[p] = g.turn - 1
    assert any(getattr(a, "from_hidden", False) for a in g.showdown_options(p, 0))


# ---------- L20 ----------

def test_kontrolle_bleibt_im_showdown(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    bf.hidden[o] = cards["Blastcone Fae"]
    bf.hidden_turn[o] = g.turn - 1
    angreifer = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    opfer = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    bf.units += [angreifer, opfer]
    gesehen = []

    class Entferner:                                  # räumt das Feld mitten im Showdown
        def showdown(self, game, q, i, options):
            if bf.units:
                for u in list(bf.units):
                    game._kill(u)
                game._check_deaths()                  # wie nach jeder Auflösung
                gesehen.append((bf.controller, o in bf.hidden))
            return None

    g.bots = [Entferner(), Entferner()]
    g._showdown(p, 0)
    assert gesehen == [(o, True)]                     # Kontrolle und verdeckte Karte bleiben im Showdown
    assert bf.controller is None and o not in bf.hidden   # erst danach verliert o die Kontrolle


# ---------- L21 ----------

def test_burn_out_wiederholt_sich(cards, decks):
    g, p, o = _spiel(decks)
    g.players[p].library = []
    g.players[p].trash = []
    g.players[o].points = 5
    g._draw(p)
    assert g.players[o].points >= 8 and g.winner == o


# ---------- L35: Token-Eigenschaften (187) ----------

@pytest.mark.parametrize("prm, tag, kw", [
    ({"count": 1, "might": 1, "tag": "Bird"}, "Bird", "DEFLECT"),          # 187.7
    ({"count": 1, "might": 3, "tag": "Sprite", "temporary": True}, "Fae", None),   # 187.2
    ({"count": 1, "might": 2, "sand": True}, "Shurima", None),             # 187.3
    ({"count": 1, "might": 1, "tag": "Tentacle"}, "Bilgewater", None),     # 187.10
])
def test_token_eigenschaften(cards, decks, prm, tag, kw):
    g, p, o = _spiel(decks)
    g._fx_tokens(p, prm, None, None)
    t = g._last_tokens[0]
    assert tag in t.card.tags
    if kw:
        assert t.kw(kw)


# ---------- L23: SHIELD/ASSAULT aus mehreren Quellen addieren (807.2, 814.2) ----------

def test_shield_aus_ausruestung_wird_addiert(cards):
    from riftbound.engine import GearInst
    poro = Unit(cards["Stalwart Poro"], 0, exhausted=False)            # SHIELD
    poro.gear.append(GearInst(cards["Cloth Armor"]))                   # SHIELD 2
    assert poro.kw("SHIELD") == 3
    poro.temp_kw = {"SHIELD": 3}                                       # Block: SHIELD 3 this turn
    assert poro.kw("SHIELD") == 6


def test_angehaengte_temporary_ausruestung_bleibt(cards, decks):
    from riftbound.engine import GearInst
    g, p, o = _spiel(decks)
    u = Unit(cards["Shipyard Skulker"], p, exhausted=False)
    axt = GearInst(cards["Spinning Axe"])
    u.gear.append(axt)
    g.players[p].base.append(u)
    lose = GearInst(cards["Spinning Axe"])
    g.players[p].gear.append(lose)
    g.end_turn()
    g.end_turn() if g.active != p else None
    while g.active != p:
        g.end_turn()
    g.start_turn()
    assert axt in u.gear                              # 722.2: angehängt, TEMPORARY inaktiv
    assert lose not in g.players[p].gear              # unangehängt: stirbt


def test_gestunnte_einheit_darf_bewegt_werden(cards, decks):
    g, p, o = _spiel(decks)
    u = Unit(cards["Mega-Mech"], p, exhausted=False)
    u.stunned = True                                  # 424.1: Stun verbietet das Bewegen nicht
    g.players[p].base.append(u)
    g._fx_move_friendly(p, {}, None, None)
    assert u not in g.players[p].base


# ---------- L28: Kampf auch nach Ankunft durch Effekte (190.3.a, 452) ----------

def test_ankunft_durch_effekt_loest_kampf_aus(cards, decks):
    from riftbound.engine import Activate
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    verteidiger = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    bf.units.append(verteidiger)
    mech = Unit(cards["Mega-Mech"], p, exhausted=False)

    def effekt(action):                               # z. B. Tausch/Blink: Einheit erscheint am Schlachtfeld
        bf.units.append(mech)

    g._apply = effekt
    g.apply(Activate(0, 0))
    assert verteidiger not in bf.units and bf.controller == p


def test_ohne_gegner_wird_erobert(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[1]
    bf.units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))   # z. B. Token "here"
    g._umkaempft_pruefen()
    assert bf.controller == p


# ---------- L36: DISARM (831) ----------

def test_disarm_beim_angriff(cards, decks):
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    feind = Unit(cards["Mega-Mech"], o, exhausted=False)                # 8 Might
    woanders = Unit(cards["Mega-Mech"], o, exhausted=False)
    g.battlefields[1].units.append(woanders)
    bf.units += [Unit(cards["Disposal Expert"], p, exhausted=False), feind]   # DISARM 2
    g._combat = lambda *a, **k: None
    g._showdown(p, 0)
    assert g.might(feind) == 6 and g.might(woanders) == 8


# ---------- L14: DEFLECT als Zusatzkosten (809.1.c) ----------

def test_deflect_nur_gegen_zusatzkosten(cards, decks):
    g, p, o = _spiel(decks)
    ziel = Unit(cards["Angler Wyrm"], o, exhausted=False)               # 8 Might, DEFLECT
    g.battlefields[0].units.append(ziel)
    eff = [("shrink", {"n": 2})]
    g._resolve(p, eff, source=cards["Frigid Touch"], combat_bf=None)    # keine Power: nicht wählbar
    assert g.might(ziel) == 8
    g.players[p].runes = [Rune("Fury")]
    g._resolve(p, eff, source=cards["Frigid Touch"], combat_bf=None)
    assert g.might(ziel) == 6 and not g.players[p].runes              # Power: Rune recycelt


# ---------- L34: verdeckter Zauber zielt nur an seinem Schlachtfeld (811.1.d.2) ----------

def test_verdeckter_zauber_zielt_am_eigenen_schlachtfeld(cards, decks):
    g, p, o = _spiel(decks)
    hier = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    dort = Unit(cards["Mega-Mech"], o, exhausted=False)                 # stärker, wäre sonst das Ziel
    g.battlefields[1].units.append(hier)
    g.battlefields[0].units.append(dort)
    g.battlefields[1].controller = p
    g.battlefields[1].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    stun = cards["Facebreaker"]
    g.battlefields[1].hidden[p] = stun
    g.battlefields[1].hidden_turn[p] = g.turn - 1
    g.bots = [None, None]
    assert g.play_card(p, PlayCard(stun, dest=1, from_hidden=True))
    assert hier.stunned and not dort.stunned


# ---------- L24: REPEAT (820) ----------

def test_repeat_wirkt_zweimal_wenn_bezahlt(cards, decks):
    g, p, o = _spiel(decks)
    ruf = cards["Desert's Call"]                       # REPEAT 2: Sand Soldier
    g.players[p].runes = [Rune(ruf.domains[0]) for _ in range(ruf.energy + ruf.power + 2)]
    g.players[p].hand.append(ruf)
    g.bots = [None, None]
    assert g.play_card(p, PlayCard(ruf))
    assert sum(u.card.name == "Sand Soldier" for u in g.players[p].base) == 2


def test_repeat_ohne_mittel_einmal(cards, decks):
    g, p, o = _spiel(decks)
    ruf = cards["Desert's Call"]
    g.players[p].runes = [Rune(ruf.domains[0]) for _ in range(ruf.energy + ruf.power)]
    g.players[p].hand.append(ruf)
    g.bots = [None, None]
    assert g.play_card(p, PlayCard(ruf))
    assert sum(u.card.name == "Sand Soldier" for u in g.players[p].base) == 1


# ---------- L31: kein Cleanup während der Auflösung (321, 158.3) ----------

def test_tod_erst_nach_vollstaendiger_aufloesung(cards, decks):
    g, p, o = _spiel(decks)
    opfer = Unit(cards["Shipyard Skulker"], o, exhausted=False)        # 3 Might
    bf = g.battlefields[0]
    bf.units.append(opfer)
    g.players[p].library = [cards["Shipyard Skulker"]] * 3
    gesehen = []
    alt = g._fx_draw
    g._fx_draw = lambda *a: (gesehen.append(opfer in bf.units), alt(*a))
    g._resolve(p, [("damage", {"n": 3, "count": 1, "who": "enemy"}), ("draw", {"n": 1})],
               source=cards["Frigid Touch"], combat_bf=None)
    assert gesehen == [True]                          # während der Auflösung noch da
    assert opfer not in bf.units                      # im Cleanup danach gestorben


def test_nutzbarkeitspruefung_zahlt_kein_deflect(cards, decks):
    g, p, o = _spiel(decks)
    g.battlefields[0].units.append(Unit(cards["Angler Wyrm"], o, exhausted=False))   # DEFLECT
    g.players[p].runes = [Rune("Fury")]
    g._aufloesung = 1                                 # auch mitten in einer Auflösung
    assert g._effects_have_use(p, [("shrink", {"n": 2})], None)
    assert g._spell_has_use(p, cards["Frigid Touch"], None)
    g._aufloesung = 0
    assert len(g.players[p].runes) == 1


def test_showdown_erst_nach_der_aufloesung(cards, decks):
    # Bewegt ein Zauber eine Einheit an ein Schlachtfeld, kämpft sie erst nach der Auflösung (321, 190.3.a)
    g, p, o = _spiel(decks)
    bf = g.battlefields[0]
    bf.controller = o
    feind = Unit(cards["Shipyard Skulker"], o, exhausted=False)
    bf.units.append(feind)
    for j in range(1, len(g.battlefields)):            # andere Felder schon eigene: nur Feld 0 lohnt
        g.battlefields[j].controller = p
        g.battlefields[j].units.append(Unit(cards["Shipyard Skulker"], p, exhausted=False))
    g.players[p].base.append(Unit(cards["Mega-Mech"], p, exhausted=False))
    kaempfe = []
    alt = g._showdown_ablauf
    g._showdown_ablauf = lambda a, i: (kaempfe.append(g._aufloesung), alt(a, i))
    from riftbound.engine import Activate

    def zauber(action):
        g._resolve(p, [("move_friendly", {})], source=cards["Frigid Touch"], combat_bf=None)

    g._apply = zauber
    g.apply(Activate(0, 0))
    assert kaempfe and all(n == 0 for n in kaempfe)
    assert feind not in bf.units and bf.controller == p


# ---------- L22: Sieg nur mit mehr Punkten als der Gegner (474) ----------

def test_kein_sieg_bei_punktgleichstand(cards, decks):
    from riftbound.engine import WIN_POINTS
    g, p, o = _spiel(decks)
    g.players[o].points = WIN_POINTS
    g.players[p].points = WIN_POINTS - 1
    g._gain_points(p, 1)
    assert g.winner is None
    g._gain_points(p, 1)
    assert g.winner == p


def test_verliehene_shield_werden_addiert():
    from riftbound.engine import _kw_mischen
    assert _kw_mischen({"SHIELD": 1, "TANK": 1}, {"SHIELD": 2, "TANK": 1}) == {"SHIELD": 3, "TANK": 1}
