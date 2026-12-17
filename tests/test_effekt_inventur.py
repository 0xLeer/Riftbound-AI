"""Tests für scripts/effekt_inventur.py (nur Analyse, kein Parser-Code)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import effekt_inventur as ei  # noqa: E402


def test_saetze_ohne_erinnerungstext_und_keyword_zeilen():
    text = "REACTION (Play any time.)\nDeal 3 to a unit. Draw 1.\nTANK"
    assert ei.sentences(text) == ["Deal 3 to a unit", "Draw 1"]


def test_ein_satz_mehrere_typen():
    t = ei.typen("When you play me, deal 2 to a unit and draw 1")
    assert "Schaden" in t and "Karten ziehen" in t


def test_energiekosten_sind_keine_runen():
    assert "Runen/Energie" not in ei.typen("You may play it, ignoring its Energy cost")
    assert "Runen/Energie" in ei.typen("Channel 1 rune exhausted")


def test_unbekannter_satz_ist_sonstiges():
    assert ei.typen("Opponents can't play spells this turn") == ["Sonstiges"]


def test_nicht_verstanden_auch_bei_abgeschnittenem_vorsatz():
    un = [ei._norm("deal damage equal to my SHIELD to a unit")]
    assert ei.nicht_verstanden("When I move, you may deal damage equal to my SHIELD to a unit", un)
    assert not ei.nicht_verstanden("Draw 1", un)


def test_gold_liste_formate(tmp_path):
    p = tmp_path / "g.json"
    p.write_text(json.dumps([{"set": "rad", "name": "Hush", "effekttyp": "Konter"}, "Pit Rookie"]))
    assert ei.lade_gold(p) == {ei.card_key("Hush"), ei.card_key("Pit Rookie")}
    assert ei.lade_gold(None) == set()


def test_inventur_echte_daten_rangfolge():
    res = ei.inventur()
    assert res["neuestes_set"] == "RAD"
    ranked = [r for r in res["typen"] if r["rang"] is not None]
    assert [r["rang"] for r in ranked] == list(range(1, len(ranked) + 1))
    assert res["typen"][-1]["typ"] == "Sonstiges" and res["typen"][-1]["rang"] is None
    prios = [r["prioritaet"] for r in ranked]
    assert prios == sorted(prios, reverse=True)


def test_might_als_bedingung_ist_kein_buff():
    assert "Might ändern/Buff" not in ei.typen("Move a unit with 3 Might or less")
    assert "Might ändern/Buff" not in ei.typen("Deal damage equal to its Might to a unit")
    assert "Might ändern/Buff" in ei.typen("Give a unit +2 Might this turn")
    assert "Might ändern/Buff" in ei.typen("Give a unit –2 Might this turn")


def test_ausloeser_und_kosten_zaehlen_nicht_als_effekt():
    assert "Bewegen" not in ei.typen("When I move, draw 1")
    assert "Karten ziehen" in ei.typen("When I move, draw 1")
    assert "Erschöpfen" not in ei.typen("exhaust: Draw 1")
    assert "Bewegen" not in ei.typen("The first time I move each turn, ADD 1R")
    assert "Bewegen" in ei.typen("Move a friendly unit to its base")
