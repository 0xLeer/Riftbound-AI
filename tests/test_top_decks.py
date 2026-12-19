"""Tests für das Prüfset der Top-Decks (#87): Auswahl der Decks, Kartenplätze, Kennzahl, Ratsche."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import top_decks as td  # noqa: E402
from pruefset.karten import TESTS  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402

BEKANNT = {c.name for c in load_cards().values()}


def test_matrix_name():
    assert td.matrix_name("Sett, The Boss") == "SETT"
    assert td.matrix_name("Kai'sa, Daughter of the Void") == "KAI'SA"
    assert td.matrix_name("Master Yi, Wuju Bladesman") == "MASTER YI"
    assert td.matrix_name("Master Yi, Wuju Master") == "MASTER YI #2"


def test_karten_name():
    assert td.karten_name("Sett, Kingpin", BEKANNT) == "Sett - Kingpin"
    assert td.karten_name("Reksai, Void Burrower", BEKANNT) == "Rek'Sai - Void Burrower"
    assert td.karten_name("Pit Rookie", BEKANNT) == "Pit Rookie"


def test_top_decks_aus_echten_daten():
    top = td.top_decks()
    assert td.MIN_DECKS <= len(top) <= td.MAX_DECKS
    werte = [d["erwartet"] for d in top]
    assert werte == sorted(werte, reverse=True)
    assert all(d["partien"] >= td.MIN_MATCHES for d in top)
    assert top[0]["matrix"] == "SETT"          # Stand 15.12.2026: Sett 56,6 % (Meta-Radar)


def test_44_plaetze_je_deck():
    for d in td.pruefplaetze(td.top_decks(), BEKANNT):
        assert sum(d["plaetze"].values()) == 44, d["matrix"]
        assert d["legende"] in BEKANNT and d["legende"] in d["plaetze"]
        assert all(name in BEKANNT for name in d["plaetze"]), d["matrix"]


def test_kennzahl_zaehlt_kopien():
    decks = [{"matrix": "X", "legende": "L", "plaetze": {"A": 3, "B": 1, "C": 2}}]
    erg = {"A": {"status": "korrekt"}, "B": {"status": "falsch"}, "C": {"status": "ohne Test"}}
    z = td.kennzahl(decks, erg)
    assert (z["plaetze"], z["geprueft"], z["korrekt"]) == (6, 4, 3)
    assert z["karten_korrekt"] == 1 and z["karten_geprueft"] == 2


def test_lauf_ohne_test_und_mit_fehler(monkeypatch):
    def gut():
        pass

    def schlecht():
        assert False, "kaputt"
    monkeypatch.setitem(TESTS, "Karte Gut", [gut])
    monkeypatch.setitem(TESTS, "Karte Schlecht", [gut, schlecht])
    erg = td.lauf({"Karte Gut", "Karte Schlecht", "Karte Ohne"})
    assert erg["Karte Gut"]["status"] == "korrekt"
    assert erg["Karte Schlecht"]["status"] == "falsch" and "kaputt" in erg["Karte Schlecht"]["grund"]
    assert erg["Karte Ohne"]["status"] == "ohne Test"


def test_pruefset_namen_sind_echte_karten():
    assert set(TESTS) <= BEKANNT, sorted(set(TESTS) - BEKANNT)


def test_ratsche_ist_erfuellt():
    """Wie in der CI: die beim Ausgangswert korrekten Karten bestehen weiter."""
    erg = td.lauf(set(td.PRUEF_KORREKT))
    assert all(erg[n]["status"] == "korrekt" for n in td.PRUEF_KORREKT), \
        {n: erg[n]["grund"] for n in td.PRUEF_KORREKT if erg[n]["status"] != "korrekt"}
