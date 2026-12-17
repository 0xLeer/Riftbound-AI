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
    rec.note(c, "play", True)
    rec.note(c, "attack", False)                   # Text erwartet nichts beim Angriff
    rec.note(c, "move", True)                      # ausgeführt ohne Textauslöser
    assert rec.opp[("X", "play")] == 1 and rec.fired[("X", "play")] == 1
    assert ("X", "attack") not in rec.opp
    assert rec.extra[("X", "move")] == 1


def _game_and_unit():
    from riftbound.engine import Unit
    decks = sd.top_decks(2)
    g = Game(decks[0], decks[1], seed=1)
    c = card("When you play me, draw 1.", kind="Unit", name="Testling")
    return g, Unit(c, 0)


def test_echte_partie_zaehlt_klon_nicht():
    sd.install()
    sd.REC = sd.Recorder()
    try:
        g, u = _game_and_unit()
        sd.REC.game = g
        clone = g.clone()
        assert clone is not g
        clone._trigger(u, "play", loc=-1)
        assert sum(sd.REC.events.values()) == 0          # Vorausrechnung zählt nicht
        g._trigger(u, "play", loc=-1)
        assert sd.REC.opp[("Testling", "play")] == 1      # echte Partie zählt
        assert sd.REC.fired[("Testling", "play")] == 1    # draw-Handler wirklich aufgerufen
        assert sd.REC.fx["draw"] == 1
    finally:
        sd.REC = None
        sd.uninstall()


def test_uninstall_stellt_originale_her():
    orig = Game._trigger
    sd.install()
    assert Game._trigger is not orig
    sd.uninstall()
    assert Game._trigger is orig


def test_gekonterter_zauber_zaehlt_nicht():
    sd.install()
    sd.REC = sd.Recorder()
    real = sd._ORIG["play_card"]

    def fake_play(self, p, a, combat_bf=None):   # Engine meldet Erfolg, der Zauber wurde aber gekontert
        self.stats["countered"] = self.stats.get("countered", 0) + 1
        return True
    try:
        g, _ = _game_and_unit()
        sd.REC.game = g
        sd._ORIG["play_card"] = fake_play

        class A:
            card = card("Deal 3 to a unit.", name="Blitz")
        assert Game.play_card(g, 0, A()) is True
        assert sd.REC.countered["Blitz"] == 1
        assert ("Blitz", "resolve") not in sd.REC.opp
    finally:
        sd._ORIG["play_card"] = real
        sd.REC = None
        sd.uninstall()
