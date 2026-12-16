"""Neue Textmuster des Parsers (Stufe 2, Issue #11): je Muster ein Test."""
import pytest

from riftbound.cards import Card, load_cards
from riftbound.decks import auto_deck, legends
from riftbound.effects import script_for
from riftbound.engine import Game, GearInst, Unit


def card(text, ctype="Spell", name=None, might=0, energy=1, power=0):
    return Card(id=name or text[:20], name=name or text[:40], set_id="tst", card_type=ctype, domains=("Fury",),
                energy=energy, power=power, might=might, text=text, rarity=None)


def kinds(sc, ev="resolve"):
    return [k for k, _ in sc.on(ev)]


# ---------- Parser ----------

def test_legacy_when_i_enter_und_create():
    sc = script_for(card("When I enter, create a 1 Might Recruit unit token.", "Unit", might=2))
    assert sc.on("play") == [("tokens", {"count": 1, "might": 1, "ready": False, "temporary": False, "here": False,
                                       "tag": "Recruit"})]
    assert sc.coverage == 1.0


def test_choose_satz_gehoert_zum_effekt():
    sc = script_for(card("Choose a unit. Deal 3 to it."))
    assert kinds(sc) == ["damage"] and sc.coverage == 1.0
    offen = script_for(card("Choose a unit. Its frobnication doubles."))
    assert offen.understood == 0 and len(offen.unparsed) == 2


def test_konter_ohne_bedingung_zaehlt():
    sc = script_for(card("REACTION\nCounter a spell unless its controller pays 2."))
    assert sc.counter == {} and sc.coverage == 1.0


def test_konter_mit_power_zahl():
    assert script_for(card("Counter a spell with Power cost 2 or more.")).counter == {"min_power": 2}


def test_kanalisieren_fuer_besitzer():
    sc = script_for(card("Return a friendly unit to its owner's hand. Its owner channels 1 rune exhausted."))
    assert ("channel", {"n": 1, "exhausted": True}) in sc.on("resolve")


@pytest.mark.parametrize("text,kind", [
    ("Kill a gear.", "kill_gear"),
    ("Return a gear to its owner's hand.", "bounce_gear"),
    ("Kill all units.", "kill_all"),
    ("Deal 1 to all units at battlefields.", "damage_everyone"),
    ("Deal 2 to up to one enemy unit at a battlefield.", "damage"),
    ("Banish an enemy unit at a battlefield with 3 Might or less.", "banish"),
    ("Choose an enemy unit at a battlefield. Its owner places it on the top or bottom of their Main Deck.", "tuck"),
    ("Return a unit from your trash to your hand.", "regrow"),
    ("Play a unit from your trash, ignoring its Energy cost.", "reanimate"),
    ("You score 1 point.", "score"),
    ("Choose a friendly unit. It deals damage equal to its Might to an enemy unit at a battlefield.", "might_damage"),
])
def test_neue_effektarten(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc), sc.on("resolve")
    assert sc.coverage == 1.0, sc.unparsed


def test_bedingte_might_wird_erkannt():
    sc = script_for(card("While I'm at a battlefield, I have +2 Might.", "Unit", might=2))
    assert sc.static["cond_might"] == [("at_bf", 2)] and sc.coverage == 1.0


def test_empowered_might_und_kosten_mit_oder():
    sc = script_for(card("EMPOWER\n— 1 or R (Pay either cost: Empower me.)\nEMPOWERED\n[>] I have +1 Might.", "Unit"))
    assert sc.static["empower"]["energy"] == 1 and sc.coverage == 1.0


def test_equip_kostenzeile_ist_kein_satz():
    sc = script_for(card("EQUIP\n— Spend 1 XP (Pay the cost: Attach this.)", "Gear"))
    assert sc.sentences == 0


# ---------- Engine ----------

@pytest.fixture(scope="module")
def decks():
    cards = load_cards()
    return [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d]


def test_engine_bedingte_might(decks):
    g = Game(decks[0], decks[1], seed=1)
    u = Unit(card("While I'm at a battlefield, I have +2 Might.", "Unit", name="Bf-Krieger", might=3), 0)
    g.players[0].base.append(u)
    assert g.might(u) == 3
    g.players[0].base.remove(u)
    g.battlefields[0].units.append(u)
    assert g.might(u) == 5


def test_engine_kill_gear_und_score(decks):
    g = Game(decks[0], decks[1], seed=1)
    gear = card("Nothing.", "Gear", name="Testgear", energy=3)
    g.players[1].gear.append(GearInst(gear))
    g._resolve(0, [("kill_gear", {"max_energy": 99}), ("score", {"n": 1})], source=gear, combat_bf=None)
    assert not g.players[1].gear and gear in g.players[1].trash
    assert g.players[0].points == 1


def test_engine_reanimate_und_regrow(decks):
    g = Game(decks[0], decks[1], seed=1)
    unit = card("", "Unit", name="Toter Krieger", might=4, energy=4)
    g.players[0].trash.append(unit)
    g._resolve(0, [("reanimate", {"max_energy": 5})], source=unit, combat_bf=None)
    assert any(u.card is unit for u in g.players[0].base)
    g.players[0].trash.append(unit)
    g._resolve(0, [("regrow", {"type": "unit"})], source=unit, combat_bf=None)
    assert unit in g.players[0].hand


def test_engine_kill_all_und_damage_everyone(decks):
    g = Game(decks[0], decks[1], seed=1)
    a = Unit(card("", "Unit", name="A", might=2), 0)
    b = Unit(card("", "Unit", name="B", might=1), 1)
    g.battlefields[0].units += [a, b]
    g._resolve(0, [("damage_everyone", {"n": 1, "where": "bf"})], source=a.card, combat_bf=None)
    assert b not in g.battlefields[0].units and a.damage == 1
    g._resolve(0, [("kill_all", {})], source=a.card, combat_bf=None)
    assert not g.battlefields[0].units


# ---------- Runde 2 ----------

def test_keywords_this_turn():
    sc = script_for(card("Give a unit SHIELD 3 and TANK this turn."))
    assert sc.on("resolve") == [("temp_kw", {"kws": {"SHIELD": 3, "TANK": 1}, "who": "one"})]
    sc = script_for(card("Choose a battlefield. Give friendly units there SHIELD 2 this turn."))
    assert sc.on("resolve")[0][1]["who"] == "all" and sc.coverage == 1.0


def test_optionale_zusatzkosten():
    sc = script_for(card("You may pay R as an additional cost to play me.\n"
                         "When you play me, if you paid the additional cost, ready me and give me +2 Might this turn.",
                         "Unit", might=2))
    assert sc.static["opt_cost"] == {"energy": 0, "power": 1}
    assert all(prm.get("if_paid") for _, prm in sc.on("play")) and sc.coverage == 1.0


def test_kostensenkung_der_karte():
    sc = script_for(card("If an opponent's score is within 3 points of the Victory Score, this costs 2 less.\nDraw 1."))
    assert sc.static["self_discount"] == [("opp_near_win", 2, 3)] and sc.coverage == 1.0


def test_konter_that_spell_und_gold_fuer_gegner():
    assert script_for(card("Choose a friendly unit and a spell. Counter that spell.")).counter == {}
    sc = script_for(card("Kill a gear. Its controller plays a Gold gear token exhausted."))
    assert ("gold", {"opp": True}) in sc.on("resolve")


def test_handstoerung_und_en_garde():
    sc = script_for(card("Choose an opponent. They reveal their hand. Choose a non-unit card from it, and recycle that card."))
    assert ("opp_strip", {"nonunit": True, "recycle": True}) in sc.on("resolve")
    sc = script_for(card("Give a friendly unit +1 Might this turn, then an additional +1 Might this turn "
                         "if it is the only unit you control there."))
    assert [k for k, _ in sc.on("resolve")] == ["pump", "pump_if_alone"]


def test_ready_me_macht_sich_selbst_bereit():
    sc = script_for(card("When you play me, ready me.", "Unit", might=2))
    assert sc.on("play") == [("ready", {"all": False, "self": True})]


def test_engine_zusatzkosten_und_temp_kw(decks):
    g = Game(decks[0], decks[1], seed=1)
    u = Unit(card("", "Unit", name="Schildträger", might=2), 0)
    g.battlefields[0].units.append(u)
    g._resolve(0, [("temp_kw", {"kws": {"SHIELD": 3, "TANK": 1}, "who": "one"})], source=u.card, combat_bf=0)
    assert u.kw("SHIELD") >= 3 and u.kw("TANK") == 1
    g.end_turn()
    assert u.kw("TANK") == 0
    # Effekt mit if_paid greift nur, wenn bezahlt wurde
    g._resolve(0, [("pump_self", {"n": 2, "if_paid": True})], source=u.card, combat_bf=None, me=u)
    assert u.temp == 0
    u.paid_extra = True
    g._resolve(0, [("pump_self", {"n": 2, "if_paid": True})], source=u.card, combat_bf=None, me=u)
    assert u.temp == 2


def test_engine_kostensenkung(decks):
    g = Game(decks[0], decks[1], seed=1)
    c = card("If an opponent's score is within 3 points of the Victory Score, this costs 2 less.\nDraw 1.", energy=3)
    assert g.cost(0, c)[0] == 3
    g.players[1].points = 5
    assert g.cost(0, c)[0] == 1


# ---------- Runde 3 ----------

def test_verbannen_und_neu_spielen():
    sc = script_for(card("Banish a unit, then its owner plays it to the same location, ignoring its cost."))
    assert sc.on("resolve") == [("blink", {"friendly_only": False, "where": "same"})] and sc.coverage == 1.0
    sc = script_for(card("Banish a friendly unit, then play it to base, ignoring its cost."))
    assert sc.on("resolve") == [("blink", {"friendly_only": True, "where": "base"})]


def test_opfer_faehigkeit_nutzt_effekte_beim_verlassen():
    sc = script_for(card("When this leaves the board, draw 1 and channel 1 rune exhausted.\nR, exhaust: Kill this.", "Gear"))
    ab = sc.abilities[0]
    assert ab["kill_self"] and ab["effects"] == sc.on("death") and sc.coverage == 1.0
    leer = script_for(card("R, exhaust: Kill this.", "Gear", name="Opfer ohne Wirkung"))
    assert not leer.abilities and leer.coverage == 0.0


def test_kosten_buff_und_schlachtfeld():
    sc = script_for(card("As you play this, you may spend a buff as an additional cost. If you do, ignore this spell's cost.\n"
                         "Give a unit +3 Might this turn.", energy=3))
    assert sc.static["buff_free"] and sc.coverage == 1.0
    sc = script_for(card("This costs 2 less if you've played a unit or gear to a battlefield this turn.\nGive a unit +3 Might this turn."))
    assert sc.static["self_discount"] == [("played_to_bf", 2, 0)] and sc.coverage == 1.0


def test_engine_temporaere_ausruestung_stirbt(decks):
    g = Game(decks[0], decks[1], seed=1)
    gear = card("TEMPORARY", "Gear", name="Kurzlebig")
    g.players[g.active].gear.append(GearInst(gear))
    g.start_turn()
    assert not any(x.card is gear for x in g.all_gear(g.active)) and gear in g.players[g.active].trash


def test_engine_blink_heilt_eigene_einheit(decks):
    g = Game(decks[0], decks[1], seed=1)
    u = Unit(card("", "Unit", name="Verwundet", might=4, energy=4), 0)
    u.damage = 3
    g.battlefields[0].units.append(u)
    g._resolve(0, [("blink", {"friendly_only": True, "where": "same"})], source=u.card, combat_bf=0)
    neu = [v for v in g.battlefields[0].units if v.card is u.card]
    assert len(neu) == 1 and neu[0].damage == 0 and neu[0] is not u


def test_engine_buff_ersetzt_kosten(decks):
    g = Game(decks[0], decks[1], seed=1)
    c = card("As you play this, you may spend a buff as an additional cost. If you do, ignore this spell's cost.\n"
             "Give a unit +3 Might this turn.", energy=3, name="Ruhmesruf")
    assert g.cost(0, c) == (3, 0)
    u = Unit(card("", "Unit", name="Gebufft", might=2), 0)
    u.buff = 1
    g.players[0].base.append(u)
    assert g.cost(0, c) == (0, 0)


# ---------- Runde 4 ----------

def test_astral_heron_und_shimmering_swimmer():
    sc = script_for(card("When you play your first card each turn, if I'm at a battlefield, your next card costs 2RR less.",
                         "Unit", might=7))
    assert sc.static["next_card_discount"] == {"energy": 2, "power": 2} and sc.coverage == 1.0
    sc = script_for(card("You may kill a friendly unit or gear as an additional cost to play me.\n"
                         "When you play me, if you paid the additional cost, deal 2 to a unit.", "Unit", might=3))
    assert sc.static["opt_kill"] and sc.on("play")[0][1]["if_paid"] and sc.coverage == 1.0


@pytest.mark.parametrize("text,kind", [
    ("Deal 2 to up to one enemy unit at a battlefield, then move a friendly unit.", "move_friendly"),
    ("Move any number of friendly units at a battlefield to their base.", "save"),
    ("Kill a friendly unit to give +Might equal to its Might to another friendly unit this turn. Draw 1.", "sac_pump"),
])
def test_runde4_effekte(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc) and sc.coverage == 1.0, sc.unparsed


def test_engine_astral_heron(decks):
    g = Game(decks[0], decks[1], seed=1)
    heron = Unit(card("When you play your first card each turn, if I'm at a battlefield, your next card costs 2RR less.",
                      "Unit", name="Reiher", might=7), 0)
    g.battlefields[0].units.append(heron)
    teuer = card("Draw 1.", energy=4, power=2, name="Teuer")
    assert g.cost(0, teuer) == (4, 2)
    g.players[0].cards_played = 1
    assert g.cost(0, teuer) == (2, 0)


def test_engine_bewegen_und_deathgrip(decks):
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    u = Unit(card("", "Unit", name="Läufer", might=3), p)
    g.players[p].base.append(u)
    g._resolve(p, [("move_friendly", {})], source=u.card, combat_bf=None)
    assert u not in g.players[p].base
    a = Unit(card("", "Unit", name="Stark", might=4), p)
    b = Unit(card("", "Unit", name="Futter", might=2), p)
    g.battlefields[1].units += [a, b]
    g._resolve(p, [("sac_pump", {})], source=a.card, combat_bf=1)
    assert b not in g.battlefields[1].units and a.temp == 2


@pytest.mark.parametrize("text,kind", [
    ("Each player kills one of their gear.", "cull_gear"),
    ("Return all units and gear to their owners' hands.", "bounce_all"),
    ("Kill any number of units at a battlefield with total Might 4 or less.", "kill_total"),
    ("Deal 5 damage split among any number of enemy units here.", "damage_split"),
    ("Choose an enemy unit. Kill it.", "kill"),
    ("Play two Gold gear tokens exhausted.", "gold"),
])
def test_runde4_seltene_effekte(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc) and sc.coverage == 1.0, sc.unparsed


def test_engine_kill_total_und_damage_split(decks):
    g = Game(decks[0], decks[1], seed=1)
    e1 = Unit(card("", "Unit", name="E1", might=2, energy=3), 1)
    e2 = Unit(card("", "Unit", name="E2", might=2, energy=2), 1)
    e3 = Unit(card("", "Unit", name="E3", might=3, energy=5), 1)
    g.battlefields[0].units += [e1, e2, e3]
    g._resolve(0, [("kill_total", {"n": 4})], source=e1.card, combat_bf=None)
    assert len(g.battlefields[0].units_of(1)) == 1          # zwei Einheiten mit zusammen 4 Might
    f1 = Unit(card("", "Unit", name="F1", might=2), 1)
    f2 = Unit(card("", "Unit", name="F2", might=3), 1)
    g.battlefields[1].units += [f1, f2]
    g._resolve(0, [("damage_split", {"n": 5})], source=f1.card, combat_bf=1)
    assert not g.battlefields[1].units_of(1)


# ---------- Runde 5: DEPLOY-Ausrüstung, Empower ----------

def test_deploy_ausruestung_wird_verstanden():
    good = script_for(card("DEPLOY (Play this only to a battlefield.)\nWhen you play this, discard 1, then draw 3.\n"
                           "When you hold here, return this to its owner's hand.", "Gear", name="Gutes Zeug"))
    assert good.on("hold") == [("return_this", {})] and good.coverage == 1.0
    portal = script_for(card("DEPLOY\nFriendly units here have GANKING.", "Gear", name="Portal"))
    assert portal.static["here_kw"] == {"GANKING": 1} and portal.coverage == 1.0
    std = script_for(card("DEPLOY\nWhen one or more friendly units attack here, give one of them +2 Might this turn.",
                          "Gear", name="Standarte"))
    assert std.on("attack") == [("pump", {"n": 2})]


def test_kayle_und_tornado_warrior():
    k = script_for(card("EMPOWER\n3 (3: Empower me.)\nI can be EMPOWERED up to three times.\n"
                        "I have +2 Might for each time I'm EMPOWERED.\n"
                        "While I'm EMPOWERED three times, I have DEFLECT 3 and GANKING.", "Unit", name="Kayle-Test", might=3))
    assert k.static["empowered_kw"] == {"times": 3, "kws": {"DEFLECT": 3, "GANKING": 1}} and k.coverage == 1.0
    t = script_for(card("HIDDEN\nWhen you play me from face down, you may empower something here. Disempower it at end of turn.",
                        "Unit", name="Tornado-Test", might=3))
    assert t.on("play") == [("empower_here", {})] and t.coverage == 1.0


def test_engine_deploy_aura_halten_und_zurueck(decks):
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    portal = GearInst(card("DEPLOY\nFriendly units here have GANKING.", "Gear", name="Portal2"), loc=0)
    g.players[p].gear.append(portal)
    u = Unit(card("", "Unit", name="Läufer2", might=2), p)
    g.battlefields[0].units.append(u)
    g.might(u)
    assert u.kw("GANKING") == 1
    good = GearInst(card("DEPLOY\nWhen you hold here, return this to its owner's hand.", "Gear", name="Gutes2"), loc=0)
    g.players[p].gear.append(good)
    g._gear_trigger(p, "hold", 0)
    assert good.card in g.players[p].hand and good not in g.players[p].gear
    # Gegner hält das Schlachtfeld: DEPLOY-Ausrüstung dort stirbt
    g.battlefields[0].units.remove(u)
    e = Unit(card("", "Unit", name="Halter", might=2), 1 - p)
    g.battlefields[0].units.append(e)
    g.battlefields[0].controller = 1 - p
    g.end_turn()
    g.start_turn()
    assert portal not in g.players[p].gear


def test_engine_kayle_keywords_ab_drei_mal(decks):
    g = Game(decks[0], decks[1], seed=1)
    k = Unit(card("EMPOWER\n3 (3: Empower me.)\nI can be EMPOWERED up to three times.\n"
                  "I have +2 Might for each time I'm EMPOWERED.\n"
                  "While I'm EMPOWERED three times, I have DEFLECT 3 and GANKING.", "Unit", name="Kayle-E", might=3), 0)
    k.empowered = 2
    assert k.kw("DEFLECT") == 0
    k.empowered = 3
    assert k.kw("DEFLECT") == 3 and k.kw("GANKING") == 1


# ---------- Runde 6: Schadensschutz, Imperial Decree, Elder Dragon, Dragon Form, Empower ohne Energie ----------

@pytest.mark.parametrize("text,kind", [
    ("REACTION\nChoose a unit. Prevent the next 7 damage that would be dealt to it this turn.", "prevent"),
    ("Choose a unit. The next time that unit would be dealt damage this turn, prevent it. Draw 1.", "prevent"),
    ("ACTION\nWhen any unit takes damage this turn, kill it.", "decree"),
    ("Choose a unit. Its base Might becomes 5 this turn.", "base_might"),
])
def test_runde6_effekte(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc) and sc.coverage == 1.0, sc.unparsed


def test_empower_ohne_energiekosten_wird_verstanden():
    grey = script_for(card("EMPOWER\n— Kill a friendly unit (Pay the cost: Empower me.)\nEMPOWERED\n[>] I have +2 Might.",
                           "Unit", name="Grey-Test", might=4))
    assert grey.static["empower"]["alt"] == "sac" and grey.coverage == 1.0
    wit = script_for(card("When a combat that I was in ends, empower me. (I become Empowered.)\nEMPOWERED\n"
                          "[>] I have +2 Might.", "Unit", name="Witness-Test", might=2))
    assert wit.on("combat_end") == [("empower_self", {})] and wit.coverage == 1.0
    dragon = script_for(card("Any amount of your damage is enough to kill enemy units.", "Unit", name="Drache-T", might=8))
    assert dragon.static["deathtouch"] and dragon.coverage == 1.0


def test_engine_verhinderter_schaden(decks):
    g = Game(decks[0], decks[1], seed=1)
    u = Unit(card("", "Unit", name="Geschützt", might=3), 0)
    g.battlefields[0].units.append(u)
    g._resolve(0, [("prevent", {"n": 7})], source=u.card, combat_bf=0)
    u.damage = 5
    g._check_deaths()
    assert u in g.battlefields[0].units          # 5 Schaden, 7 verhindert
    g._assign(9, [u])                            # Gegner muss Extra-Schaden zuweisen
    g._check_deaths()
    assert u not in g.battlefields[0].units


def test_engine_imperial_decree_und_elder_dragon(decks):
    g = Game(decks[0], decks[1], seed=1)
    e = Unit(card("", "Unit", name="Großer", might=6), 1)
    g.battlefields[0].units.append(e)
    g._resolve(0, [("decree", {})], source=e.card, combat_bf=0)
    e.damage = 1
    g._check_deaths()
    assert e not in g.battlefields[0].units
    g.decree = False
    d = Unit(card("Any amount of your damage is enough to kill enemy units.", "Unit", name="Drache-E", might=8), 0)
    e2 = Unit(card("", "Unit", name="Großer2", might=6), 1)
    g.battlefields[1].units += [d, e2]
    e2.damage = 1
    g._check_deaths()
    assert e2 not in g.battlefields[1].units and d in g.battlefields[1].units


def test_engine_empower_durch_opfern(decks):
    from riftbound.engine import Empower
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    grey = Unit(card("EMPOWER\n— Kill a friendly unit (Pay the cost: Empower me.)\nEMPOWERED\n[>] I have +2 Might.",
                     "Unit", name="Grey-E", might=4), p)
    tok = Unit(card("", "Unit", name="Futter", might=1), p)
    g.players[p].base += [grey, tok]
    assert any(isinstance(a, Empower) and a.unit_uid == grey.uid for a in g.legal_actions())
    g.apply(Empower(grey.uid))
    assert grey.empowered == 1 and g.might(grey) == 6 and tok not in g.players[p].base


def test_offenes_schlachtfeld_und_empowered_ausloeser(decks):
    from riftbound.engine import PlayCard
    deck = script_for(card("You may play me to an open battlefield.", "Unit", name="Deckhand-T", might=2))
    assert deck.static["play_to_open"] and deck.coverage == 1.0
    mat = script_for(card("EMPOWER\n2R (2R: Empower me.)\nWhen I become EMPOWERED, you may choose a unit in your trash "
                          "with Energy cost no more than 3 and Power cost no more than R. Play it to your base, "
                          "ignoring its cost.", "Unit", name="Matriarch-T", might=4))
    assert mat.on("empowered") == [("reanimate", {"max_energy": 3})] and mat.static["empower"]["bonus"] == 0
    assert mat.coverage == 1.0
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    c = card("You may play me to an open battlefield.", "Unit", name="Deckhand-E", might=2, energy=0)
    g.players[p].hand.append(c)
    for bf in g.battlefields:
        bf.units.clear()
        bf.controller = None
    dests = {a.dest for a in g.legal_actions() if isinstance(a, PlayCard) and a.card is c}
    assert dests >= {0, 1}


# ---------- Ausrüstung beim Verlassen des Spielfelds (Kemal-Entscheidung 16.12.2026) ----------

def test_ausruestung_verlassen_loest_aus(decks):
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    trove = GearInst(card("When this leaves the board, draw 1 and channel 1 rune exhausted.\nR, exhaust: Kill this.",
                          "Gear", name="Trove-T"))
    g.players[p].gear.append(trove)
    hand = len(g.players[p].hand)
    g._fx_kill_gear(1 - p, {}, None, None)            # Gegner zerstört die Ausrüstung
    assert len(g.players[p].hand) == hand + 1
    assert g.players[p].trash.count(trove.card) == 1   # nicht doppelt im Ablagestapel
    fountain = GearInst(card("TEMPORARY\nWhen you play this, play a ready 3 Might Sprite unit token with TEMPORARY "
                             "to your base.\nDEATHKNELL\n[>] Repeat this gear's play effect.", "Gear", name="Fountain-T"))
    assert script_for(fountain.card).coverage == 1.0
    g.players[p].gear.append(fountain)
    before = len(g.players[p].base)
    g._remove_gear(p, fountain)
    assert len(g.players[p].base) == before + 1        # neuer Sprite-Token


# ---------- Runde 7: Empowered-Keywords, Empower-Kostensenkung, Kampf-Statiken ----------

def test_empowered_keywords_nur_wenn_empowered():
    c = card("EMPOWER\n3 (3: Empower me.)\nEMPOWERED\n[>] I have +2 Might and GANKING.", "Unit", name="Hunter-T", might=3)
    sc = script_for(c)
    assert sc.static["empowered_kw"] == {"times": 1, "kws": {"GANKING": 1}} and sc.coverage == 1.0
    u = Unit(c, 0)
    assert u.kw("GANKING") == 0
    u.empowered = 1
    assert u.kw("GANKING") == 1


def test_empower_kosten_je_rune(decks):
    c = card("EMPOWER\n12. This ability costs 1 less for each rune you control. (Pay the cost: Empower me.)\n"
             "EMPOWERED\n[>] I have +3 Might.", "Unit", name="Frost-T", might=5)
    sc = script_for(c)
    assert sc.static["empower"]["reduce"] == (1, None) and sc.coverage == 1.0
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    assert g._empower_energy(p, sc.static["empower"]) == max(0, 12 - len(g.players[p].runes))


@pytest.mark.parametrize("text,kind", [
    ("Give friendly units +2 Might this turn.", "pump_all"),
    ("Give two friendly units each +2 Might this turn.", "pump"),
])
def test_runde7_effekte(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc) and sc.coverage == 1.0, sc.unparsed


def test_kein_kampfschaden_und_schaden_zuletzt(decks):
    ez = card("I don't deal combat damage.", "Unit", name="Ez-T", might=4)
    cait = card("I must be assigned combat damage last.", "Unit", name="Cait-T", might=1)
    assert script_for(ez).coverage == 1.0 and script_for(cait).coverage == 1.0
    g = Game(decks[0], decks[1], seed=1)
    u = Unit(ez, 0)
    g.battlefields[0].units.append(u)
    assert g.combat_power(u, True) == 0
    c, o = Unit(cait, 1), Unit(card("", "Unit", name="Anderer", might=3), 1)
    g.battlefields[1].units += [c, o]
    g._assign(3, [c, o])
    assert c.damage == 0 and o.damage == 3


@pytest.mark.parametrize("text,kind", [
    ("Return another friendly unit and an enemy unit to their owners' hands.", "bounce_both"),
    ("Return another unit at a battlefield with 3 Might or less to its owner's hand.", "bounce"),
    ("Return a unit or gear from your trash to your hand.", "regrow"),
    ("Stun an attacking unit.", "stun"),
    ("Buff up to two other friendly units.", "buff"),
    ("Kill all damaged enemy units here.", "kill_damaged"),
    ("Ready another friendly Mech.", "ready"),
])
def test_runde7_weitere_effekte(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc) and sc.coverage == 1.0, sc.unparsed


def test_engine_kill_damaged_und_buff_mehrfach(decks):
    g = Game(decks[0], decks[1], seed=1)
    a, b = Unit(card("", "Unit", name="Wund", might=5), 1), Unit(card("", "Unit", name="Heil", might=5), 1)
    a.damage = 1
    g.battlefields[0].units += [a, b]
    g._resolve(0, [("kill_damaged", {})], source=a.card, combat_bf=0)
    assert a not in g.battlefields[0].units and b in g.battlefields[0].units
    f1, f2 = Unit(card("", "Unit", name="F1b", might=2), 0), Unit(card("", "Unit", name="F2b", might=3), 0)
    g.players[0].base += [f1, f2]
    g._resolve(0, [("buff", {"count": 2})], source=f1.card, combat_bf=None)
    assert f1.buff == 1 and f2.buff == 1


def test_stammes_effekte(decks):
    mech = Card(id="m1", name="Mech-T", set_id="tst", card_type="Unit", domains=("Fury",), energy=3, power=0,
                might=3, text="", rarity=None, tags=("Mech",))
    boss = Card(id="m2", name="Boss-T", set_id="tst", card_type="Unit", domains=("Fury",), energy=3, power=0,
                might=2, text="Your Mechs have +1 Might (including me).\nYour Mechs have DEFLECT and GANKING.",
                rarity=None, tags=("Mech",))
    assert script_for(boss).coverage == 1.0
    g = Game(decks[0], decks[1], seed=1)
    a, b = Unit(mech, 0), Unit(boss, 0)
    g.players[0].base += [a, b]
    assert g.might(a) == 4 and g.might(b) == 3 and a.kw("GANKING") == 1
    herald = card("Your Dragons' Energy costs are reduced by 2, to a minimum of 1.", "Unit", name="Herald-T", might=2)
    assert script_for(herald).coverage == 1.0
    g.players[0].base.append(Unit(herald, 0))
    drache = Card(id="d1", name="Drache-T2", set_id="tst", card_type="Unit", domains=("Fury",), energy=6, power=0,
                  might=6, text="", rarity=None, tags=("Dragon",))
    assert g.cost(0, drache)[0] == 4
    assert script_for(card("I enter ready if you control another Dragon.", "Unit", name="Dire-T")).static.get(
        "enter_ready") is None


# ---------- Runde 8 ----------

@pytest.mark.parametrize("text,kind", [
    ("Burn 2.", "burn"),
    ("Units you play this turn enter ready.", "enter_ready_turn"),
    ("Double a friendly unit's Might this turn.", "double_might"),
])
def test_runde8_effekte(text, kind):
    sc = script_for(card(text))
    assert kind in kinds(sc) and sc.coverage == 1.0, sc.unparsed


def test_runde8_statiken(decks):
    farron = card("Other friendly units here have ASSAULT.", "Unit", name="Farron-T", might=3)
    draven = card("My Might is increased by your points.", "Unit", name="Draven-T", might=2)
    swarm = card("I cost 2 less for each battlefield you've conquered this turn.", "Unit", name="Swarm-T",
                 might=4, energy=6)
    for c in (farron, draven, swarm):
        assert script_for(c).coverage == 1.0, script_for(c).unparsed
    g = Game(decks[0], decks[1], seed=1)
    f, o = Unit(farron, 0), Unit(card("", "Unit", name="Mitläufer", might=2), 0)
    g.battlefields[0].units += [f, o]
    g.might(o)
    assert o.kw("ASSAULT") == 1
    d = Unit(draven, 0)
    g.players[0].base.append(d)
    g.players[0].points = 3
    assert g.might(d) == 5
    g.players[0].conquered_turn = 2
    assert g.cost(0, swarm)[0] == 2
    g._fx_burn(1, {"n": 2}, None, None)
    assert len(g.players[0].trash) >= 2


def test_runde8_auren_und_kosten(decks):
    mon = card("Friendly units have DEFLECT.", "Gear", name="Monument-T")
    trash = card("I cost 1 less for each card in your trash.", "Unit", name="Trash-T", might=5, energy=7)
    for c in (mon, trash):
        assert script_for(c).coverage == 1.0, script_for(c).unparsed
    assert script_for(mon).static["all_kw"] == {"DEFLECT": 1}
    g = Game(decks[0], decks[1], seed=1)
    u = Unit(card("", "Unit", name="Mitläufer", might=2), 0)
    g.players[0].base.append(u)
    g.players[0].base.append(Unit(card("Friendly units have DEFLECT.", "Unit", name="Mon-U", might=1), 0))
    g.might(u)
    assert u.kw("DEFLECT") == 1
    g.players[0].trash = list(g.players[0].trash) + [trash] * 3
    n = len(g.players[0].trash)
    assert g.cost(0, trash)[0] == max(0, 7 - n)


# ---------- Runde 9 ----------

@pytest.mark.parametrize("text,kind", [
    ("When I move, reveal the top card of your Main Deck. If it's a gear, draw it. Otherwise, recycle it.", "reveal_draw"),
    ("Double a friendly unit's Might this turn. Give it TEMPORARY.", "double_might"),
    ("Kill all gear.", "kill_all_gear"),
    ("When you play me, return all units with 2 Might or less to their owners' hands.", "bounce_all"),
    ("Each player discards their hand, then draws 4.", "wheel"),
    ("Move a unit from a battlefield to its base.", "displace"),
    ("When you play me, play four Gold gear tokens exhausted.", "gold"),
])
def test_runde9_effekte(text, kind):
    sc = script_for(card(text))
    alle = [k for ev in sc.triggers for k, _ in sc.on(ev)]
    assert kind in alle and sc.coverage == 1.0, sc.unparsed


def test_runde9_statiken(decks):
    texte = ["Your units have +2 Might.", "Your token units have TANK.", "Your tokens enter ready.",
             "While I'm at a battlefield, opponents can't score points.",
             "Your DEATHKNELL effects trigger an additional time.",
             "I get +1 Might for each buffed friendly unit at my battlefield.",
             "Other buffed friendly units at my battlefield have +2 Might.",
             "I have +2 Might while I'm attacking with another unit.",
             "While you have 8+ runes, I have +4 Might.",
             "I cost 2 less to play from anywhere other than your hand."]
    for t in texte:
        sc = script_for(card(t, "Unit", name="T-" + t[:12], might=2))
        assert sc.coverage == 1.0, (t, sc.unparsed)
    g = Game(decks[0], decks[1], seed=1)
    ward = Unit(card("Your units have +2 Might.", "Unit", name="Ward-T", might=1), 0)
    tianna = Unit(card("While I'm at a battlefield, opponents can't score points.", "Unit", name="Tianna-T", might=3), 1)
    g.players[0].base.append(ward)
    assert g.might(ward) == 3
    g.battlefields[0].units.append(tianna)
    vorher = g.players[0].points
    g._gain_points(0, 1)
    assert g.players[0].points == vorher
    yi = Unit(card("While you have 8+ runes, I have +4 Might.", "Unit", name="Yi-T", might=3), 1)
    assert g.might(yi) == 3


def test_keyword_zeilen_mit_komma_und_kleinschreibung():
    from riftbound.cards import parse_keywords
    assert parse_keywords("ASSAULT 2\n, SHIELD 2 (+2 Might while I'm an attacker or defender.)")["SHIELD"] == 2
    assert parse_keywords("Ganking (I can move from battlefield to battlefield.)")["GANKING"] == 1


def test_runde9_engine_effekte(decks):
    g = Game(decks[0], decks[1], seed=1)
    g._fx_wheel(0, {}, None, None)
    assert len(g.players[0].hand) == 4 and len(g.players[1].hand) == 4
    lib = g.players[0].library
    oben = lib[-1]
    g._fx_reveal_draw(0, {"filter": "unit"}, None, None)
    assert (oben in g.players[0].hand) == (oben.card_type.endswith("Unit")) or lib[0] is oben
    g.players[1].gear.append(GearInst(card("", "Gear", name="Zahnrad-T")))
    g._fx_kill_all_gear(0, {}, None, None)
    assert not g.all_gear(1)


def test_review_runde8_9(decks):
    """Review PR #46: Ephemeral Ward (Einheit) stirbt beim Ausspielen einer Einheit, Karthus doppelt Deathknell,
    "this turn"-Effekte enden am Zugende."""
    from riftbound.engine import PlayCard
    g = Game(decks[0], decks[1], seed=1)
    ward = Unit(card("Your units have +2 Might.\nWhen you play a unit, kill this.", "Unit", name="Ward-U", might=2), 0)
    g.players[0].base.append(ward)
    assert g.might(ward) == 4
    neu = card("", "Unit", name="Neu-T", might=1, energy=0)
    g.players[0].hand.append(neu)
    g.active = 0
    assert g.play_card(0, PlayCard(neu))
    assert ward not in g.all_units(0)
    karthus = Unit(card("Your DEATHKNELL effects trigger an additional time.", "Unit", name="Karthus-T", might=3), 0)
    g.players[0].base.append(karthus)
    knell = Unit(card("DEATHKNELL — Draw 1.", "Unit", name="Knell-T", might=1), 0)
    g.players[0].base.append(knell)
    hand = len(g.players[0].hand)
    g._kill(knell)
    assert len(g.players[0].hand) == hand + 2
    g.players[1].enter_ready_turn = True
    g.end_turn()
    assert not g.players[1].enter_ready_turn
