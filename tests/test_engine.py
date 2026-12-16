import random

import pytest

from riftbound.bots import GreedyBot, RandomBot
from riftbound.cards import load_cards, parse_keywords
from riftbound.decks import auto_deck, legends
from riftbound.engine import WIN_POINTS, Game, Move, PlayUnit, Rune, Unit


@pytest.fixture(scope="module")
def cards():
    return load_cards()


@pytest.fixture(scope="module")
def decks(cards):
    out = [auto_deck(cards, leg) for leg in legends(cards)]
    return [d for d in out if d]


def test_keywords_parsed():
    assert parse_keywords("ASSAULT (+2 Might while I'm an attacker.)") == {"ASSAULT": 2}
    assert parse_keywords("TANK\nWhen you play me, draw 1.") == {"TANK": 1}
    # Bedingtes Keyword mitten im Satz zählt nicht
    assert parse_keywords("If you've discarded a card this turn, I have ASSAULT.") == {}


def test_auto_decks_are_legal(decks):
    assert len(decks) >= 20
    for d in decks:
        assert d.validate() == [], d.name


def test_setup(decks):
    g = Game(decks[0], decks[1], seed=3)
    for p in g.players:
        assert len(p.hand) == 4 and len(p.library) == 35 and len(p.rune_deck) == 12


def test_second_player_channels_three(decks):
    g = Game(decks[0], decks[1], seed=3)
    g.start_turn(); g.end_turn(); g.start_turn()
    assert len(g.players[g.first].runes) == 2
    assert len(g.players[1 - g.first].runes) == 3


def test_conquer_empty_battlefield_scores(decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    p = g.active
    u = Unit(decks[0].main[0], p, exhausted=False)
    g.players[p].base.append(u)
    g.apply(Move((u.uid,), -1, 0))
    assert g.battlefields[0].controller == p and g.players[p].points == 1
    assert u.exhausted


def test_combat_and_tank(cards, decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    p, o = g.active, 1 - g.active
    big = max((c for c in cards.values() if c.is_unit), key=lambda c: c.might)
    small = min((c for c in cards.values() if c.is_unit and c.might > 0), key=lambda c: c.might)
    defender = Unit(small, o, exhausted=False)
    g.battlefields[0].units.append(defender)
    g.battlefields[0].controller = o
    attacker = Unit(big, p, exhausted=False)
    g.players[p].base.append(attacker)
    g.apply(Move((attacker.uid,), -1, 0))
    assert defender not in g.battlefields[0].units
    assert g.battlefields[0].controller == p


def test_final_point_rule(decks):
    g = Game(decks[0], decks[1], seed=1)
    g.start_turn()
    p = g.active
    g.players[p].points = WIN_POINTS - 1
    hand = len(g.players[p].hand)
    u = Unit(decks[0].main[0], p, exhausted=False)
    g.players[p].base.append(u)
    g.apply(Move((u.uid,), -1, 0))
    # Nur ein Schlachtfeld gewertet -> kein Sieg, stattdessen Karte ziehen
    assert g.winner is None and len(g.players[p].hand) == hand + 1


def test_payment_power_needs_matching_domain(decks):
    g = Game(decks[0], decks[1], seed=1)
    p = g.active
    g.players[p].runes = [Rune("Fury"), Rune("Fury")]
    assert g._payment_plan(p, 1, 1, ("Calm",)) is None
    assert g._payment_plan(p, 1, 1, ("Fury",)) is not None


def test_many_games_terminate(decks):
    rng = random.Random(0)
    for s in range(100):
        a, b = rng.sample(decks, 2)
        w = Game(a, b, seed=s).play([GreedyBot(), RandomBot(s)])
        assert w in (0, 1, -1)


def test_greedy_beats_random(decks):
    wins = sum(Game(decks[0], decks[1], seed=s).play([GreedyBot(), RandomBot(s)]) == 0 for s in range(100))
    assert wins > 80


# ---------- Effekt-System (v0.2) ----------

from riftbound.effects import script_for  # noqa: E402
from riftbound.engine import PlayCard  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402


@pytest.fixture(scope="module")
def meta(cards):
    return load_meta_decks(cards)[0]


def test_parser_common_cards(cards):
    assert script_for(cards["Punch First"]).on("resolve") == [("pump", {"n": 5})]
    assert script_for(cards["Punch First"]).speed == "action"
    assert script_for(cards["Defy"]).counter == {"max_energy": 4, "max_power": 1}
    assert ("damage", {"n": 3, "count": 2, "who": "enemy"}) in script_for(cards["Falling Star"]).on("resolve")
    assert script_for(cards["Kai'Sa - Survivor"]).on("conquer") == [("draw", {"n": 1})]
    assert script_for(cards["Vi - Peacekeeper"]).on("attack") == [("stun", {})]


def _runes(g, p, domains, n=8):
    g.players[p].runes = [Rune(d) for d in (list(domains) * n)[:n]]


def test_spell_kills_enemy_unit(cards, meta):
    g = Game(meta[0], meta[1], seed=1)
    g.start_turn()
    p, o = g.active, 1 - g.active
    enemy = Unit(cards["Pouty Poro"], o, exhausted=False)
    g.battlefields[0].units.append(enemy)
    _runes(g, p, ("Chaos", "Mind", "Fury", "Body", "Calm", "Order"))
    spell = cards["Hidden Blade"]
    g.players[p].hand.append(spell)
    assert g.play_card(p, PlayCard(spell))
    assert enemy not in g.battlefields[0].units


def test_showdown_pump_flips_combat(cards, meta):
    g = Game(meta[0], meta[1], seed=1)
    g.start_turn()
    p, o = g.active, 1 - g.active
    g.bots = [GreedyBot(), GreedyBot()]
    g.players[o].hand = []
    defender = Unit(cards["Ruin Runner"], o, exhausted=False)   # 5 Might
    g.battlefields[0].units.append(defender)
    g.battlefields[0].controller = o
    attacker = Unit(cards["Kai'Sa - Survivor"], p, exhausted=False)  # 4 Might
    g.players[p].base.append(attacker)
    g.players[p].hand = [cards["Punch First"]]
    _runes(g, p, cards["Punch First"].domains)
    g.apply(Move((attacker.uid,), -1, 0))
    assert g.battlefields[0].controller == p          # +5 Might im Showdown gewinnt den Kampf
    assert defender not in g.battlefields[0].units


def test_counter_stops_spell(cards, meta):
    g = Game(meta[0], meta[1], seed=1)
    g.start_turn()
    p, o = g.active, 1 - g.active
    g.bots = [GreedyBot(), GreedyBot()]
    g.players[o].hand = [cards["Defy"]]
    _runes(g, o, cards["Defy"].domains)
    _runes(g, p, ("Chaos", "Mind", "Fury", "Body", "Calm", "Order"))
    enemy = Unit(cards["Pouty Poro"], o, exhausted=False)
    g.battlefields[0].units.append(enemy)
    spell = cards["Hidden Blade"]
    g.players[p].hand.append(spell)
    g.play_card(p, PlayCard(spell))
    assert enemy in g.battlefields[0].units and g.stats["countered"] == 1


def test_meta_games_terminate(meta):
    rng = random.Random(3)
    for s in range(60):
        a, b = rng.sample(meta, 2)
        assert Game(a, b, seed=s).play([GreedyBot(), GreedyBot()]) in (0, 1, -1)


# ---------- Vorausschauender Bot ----------

from riftbound.bots import LookaheadBot, evaluate  # noqa: E402


def _finish(g):
    g.bots = [GreedyBot(), GreedyBot()]
    while g.winner is None:
        g.start_turn()
        for _ in range(60):
            if g.winner is not None:
                break
            a = g.bots[g.active].choose(g, g.legal_actions())
            if type(a).__name__ == "Pass":
                break
            g.apply(a)
        if g.winner is None:
            g.end_turn()
    return g.winner, g.turn, [p.points for p in g.players]


def test_clone_is_independent_and_identical(meta):
    g = Game(meta[3], meta[40], seed=9)
    for p in (0, 1):
        g.mulligan(p, [])
    g.start_turn()
    c = g.clone()
    assert _finish(c) == _finish(g)


def test_lookahead_plays_full_game(meta):
    w = Game(meta[0], meta[5], seed=2).play([LookaheadBot(width=3, samples=1), GreedyBot()])
    assert w in (0, 1, -1)


def test_evaluate_prefers_points(meta):
    g = Game(meta[0], meta[5], seed=2)
    base = evaluate(g, 0)
    g.players[0].points += 2
    assert evaluate(g, 0) > base
