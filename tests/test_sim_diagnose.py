"""Tests für scripts/sim_diagnose.py (nur Analyse, keine Engine-Änderung)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import sim_diagnose as sd  # noqa: E402
from riftbound.cards import Card  # noqa: E402
from riftbound.engine import Game  # noqa: E402


def card(text, kind="Spell", name="X"):
    return Card(id=name, name=name, set_id="ogn", card_type=kind, domains=("Fury",), energy=2, power=0,
                might=2 if kind == "Unit" else 0, text=text, rarity="common")


def test_textausloeser():
    assert sd.text_events("When you play me, draw 1.") == {"play"}
    assert sd.text_events("When you play me or I attack, deal 1 to a unit.") == {"play", "attack"}
    assert sd.text_events("DEATHKNELL — Draw 1.") == {"death"}
    assert sd.text_events("The first time I move each turn, draw 1.") == {"move"}
    assert sd.text_events("When I move from a location, draw 1.") == {"move_from"}
    assert sd.text_events("Draw 2.") == set()


def test_satzarten():
    spell = card("ACTION (Play on your turn.)\nDeal 3 to a unit. Draw 1.")
    assert sd.resolve_sentences(spell) == 2
    assert sd.sentence_kind(spell, "Do this 2 times: Deal 3 to a unit") == "sofort"
    gear = card("exhaust: Draw 1.\nIf I would die, kill this instead.", kind="Gear")
    assert sd.sentence_kind(gear, "exhaust: Draw 1") == "faehigkeit"
    assert sd.sentence_kind(gear, "If I would die, kill this instead") == "statisch"
    assert sd.resolve_sentences(gear) == 0
    unit = card("When you play me, draw 1.", kind="Unit")
    assert sd.sentence_kind(unit, "When you play me, draw 1") == "ausloeser"


def test_handler_zaehlt_nur_vorhandene():
    assert sd.has_handler([("draw", {}), ("gibt_es_nicht", {})]) == 1


def test_recorder_zaehlt_nur_erwartete_gelegenheiten():
    rec = sd.Recorder()
    c = card("When you play me, draw 1.", kind="Unit")
    rec.note(c, "play", [("draw", {"n": 1})])
    rec.note(c, "attack", [])                      # Text erwartet nichts beim Angriff
    rec.note(c, "move", [("draw", {"n": 1})])      # ausgeführt ohne Textauslöser
    assert rec.opp[("X", "play")] == 1 and rec.fired[("X", "play")] == 1
    assert ("X", "attack") not in rec.opp
    assert rec.extra[("X", "move")] == 1


def test_vorausrechnung_des_bots_zaehlt_nicht():
    sd.install()
    decks = sd.top_decks(2)
    g = Game(decks[0], decks[1], seed=1)
    sd.REC = sd.Recorder()
    try:
        sd.REC.game = g
        clone = g.clone()
        u = next(iter(clone.players[0].hand), None)
        assert clone is not g
        # Ein Ereignis in der Kopie darf nicht gezählt werden
        from riftbound.engine import Unit
        if u is not None:
            clone._trigger(Unit(u, 0), "play", loc=-1)
        assert sum(sd.REC.events.values()) == 0
    finally:
        sd.REC = None
