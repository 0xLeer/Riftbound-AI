"""Abdeckungsbericht des Parsers (scripts/parser_coverage.py, Issue #10)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from riftbound.cards import Card  # noqa: E402
from riftbound.effects import script_for  # noqa: E402
import parser_coverage  # noqa: E402


def spell(text: str, name: str = "Testzauber") -> Card:
    return Card(id=name, name=name, set_id="tst", card_type="Spell", domains=("Fury",),
                energy=1, power=0, might=0, text=text, rarity=None)


def test_unparsed_saetze_werden_gesammelt():
    sc = script_for(spell("Draw 1. Do something nobody understands."))
    assert sc.sentences == 2 and sc.understood == 1
    assert sc.unparsed == ["Do something nobody understands"]


def test_muster_fasst_zahlen_zusammen():
    assert parser_coverage.shape("I have +7 Might.") == parser_coverage.shape("I have +2 Might")


def test_bericht_laeuft_auf_echten_daten(tmp_path):
    out = tmp_path / "bericht.md"
    assert parser_coverage.main(["--out", str(out)]) == 0
    text = out.read_text(encoding="utf-8")
    assert "Turnierlisten" in text and "Je Set" in text
    assert parser_coverage.main(["--out", str(out), "--min", "1.01"]) == 1


def test_check_modus_fuer_ci(tmp_path, monkeypatch):
    # Echte Daten: 0 fehlende Karten und Abdeckung über der Untergrenze
    assert parser_coverage.main(["--check"]) == 0
    # Untergrenze über 100 % -> Fehler
    monkeypatch.setattr(parser_coverage, "MIN_STRENG", 1.01)
    assert parser_coverage.main(["--check"]) == 1


def test_check_modus_meldet_fehlende_karten(monkeypatch):
    echt = parser_coverage.load_meta_decks

    def mit_luecke(cards):
        decks, missing = echt(cards)
        return decks, missing | {"Erfundene Karte"}
    monkeypatch.setattr(parser_coverage, "load_meta_decks", mit_luecke)
    assert parser_coverage.main(["--check"]) == 1


def test_ehrliche_zaehlung_teiltreffer_und_bedingung():
    """#50: Teiltreffer, weggelassene Bedingungen und Platzhalter zählen nicht als verstanden."""
    from riftbound.cards import Card
    from riftbound.effects import script_for

    def karte(text, typ="Spell"):
        return Card(id=text[:20], name=text[:40], set_id="tst", card_type=typ, domains=("Fury",), energy=1,
                    power=0, might=0, text=text, rarity=None)

    voll = script_for(karte("Deal 3 to a unit at a battlefield."))
    assert [parser_coverage.satz_ok(z) for z in voll.saetze] == [True]
    bedingt = script_for(karte("If you control a facedown card, draw 1."))
    assert bedingt.understood == 1 and not any(parser_coverage.satz_ok(z) for z in bedingt.saetze)
    teil = script_for(karte("Draw 1 for each of your MIGHTY units."))
    assert not any(parser_coverage.satz_ok(z) for z in teil.saetze)
    platzhalter = script_for(karte("Look at the top 5 cards of your Main Deck."))
    assert not any(parser_coverage.satz_ok(z) for z in platzhalter.saetze)
    keyword = script_for(karte("TANK\nI have +1 Might.", "Unit"))
    assert any(z.get("keyword") == "TANK" and parser_coverage.satz_ok(z) for z in keyword.saetze)
