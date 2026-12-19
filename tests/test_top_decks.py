"""Tests für das Prüfset der Top-Decks (#87): Auswahl der Decks, Kartenplätze, Kennzahl, Ratsche."""
import json
import sys
import time
from pathlib import Path

import pytest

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
    assert td.matrix_name("Rek'Sai, Void Burrower") == "REKSAI"
    assert td.matrix_name("Reksai, Void Burrower") == "REKSAI"
    assert td.matrix_name("Kha'Zix, Voidreaver") == "KHAZIX"
    assert td.matrix_name("Jarvan IV, Exemplar of Demacia") == "JARVANIV"
    assert td.matrix_name("Master Yi, Wuju Bladesman") == "MASTER YI"
    assert td.matrix_name("Master Yi, Wuju Master") == "MASTER YI #2"


def test_karten_name():
    assert td.karten_name("Sett, Kingpin", BEKANNT) == "Sett - Kingpin"
    assert td.karten_name("Reksai, Void Burrower", BEKANNT) == "Rek'Sai - Void Burrower"
    assert td.karten_name("Pit Rookie", BEKANNT) == "Pit Rookie"


def _matrix(tmp_path, werte: dict[str, float], partien: dict[str, int] | None = None) -> Path:
    """Synthetische Winrate-Matrix: Legende L gewinnt gegen jeden Gegner mit werte[L] (viele Partien, kaum Glättung)."""
    namen = list(werte)
    partien = partien or {}
    rows = [{"name": n, "overall": {"wr": round(werte[n] * 100), "n": partien.get(n, 1000)},
             "vs": [None if o == n else {"wr": werte[n] * 100, "n": 100000} for o in namen]} for n in namen]
    p = tmp_path / "matrix.json"
    p.write_text(json.dumps({"header": namen, "rows": rows}), encoding="utf-8")
    return p


def test_top_decks_kappen_auffuellen_filtern(tmp_path):
    alle_s = _matrix(tmp_path, {f"L{i}": 0.60 + i / 1000 for i in range(10)})
    top = td.top_decks(alle_s)
    assert len(top) == td.MAX_DECKS and all(d["tier"] == "S" for d in top)
    assert [d["matrix"] for d in top] == [f"L{i}" for i in range(9, 1, -1)]      # beste zuerst
    alle_b = _matrix(tmp_path, {f"L{i}": 0.50 + i / 1000 for i in range(10)})
    top = td.top_decks(alle_b)
    assert len(top) == td.MIN_DECKS, "nicht auf MIN_DECKS aufgefüllt"
    wenig = _matrix(tmp_path, {**{f"L{i}": 0.60 for i in range(7)}, "Selten": 0.70}, partien={"Selten": 100})
    assert "Selten" not in [d["matrix"] for d in td.top_decks(wenig)], "Legende unter MIN_MATCHES ausgewählt"


def test_top_decks_aus_echten_daten():
    """Struktur statt Datenstand: S/A-Tier (oder auf MIN_DECKS aufgefüllt), Reihenfolge wie im Meta-Radar."""
    top = td.top_decks()
    assert td.MIN_DECKS <= len(top) <= td.MAX_DECKS
    werte = [d["erwartet"] for d in top]
    assert werte == sorted(werte, reverse=True)
    assert all(d["partien"] >= td.MIN_MATCHES for d in top)
    assert len(top) == td.MIN_DECKS or all(d["tier"] in td.SCHWELLE_TIER for d in top)


def test_plaetze_je_deck():
    decks = td.pruefplaetze(td.top_decks(), BEKANNT)
    assert len(decks) == len(td.top_decks()), "Top-Deck ohne Kartenplätze"
    for d in decks:
        n = sum(d["plaetze"].values())
        assert 40 <= n <= 48, (d["matrix"], n)
        assert d["legende"] in BEKANNT and d["legende"] in d["plaetze"]
        assert all(name in BEKANNT for name in d["plaetze"]), d["matrix"]
    if td.datenstand(decks) == td.RATSCHE_STAND:
        assert all(sum(d["plaetze"].values()) == 44 for d in decks)


def test_top_deck_ohne_liste_ist_fehler(monkeypatch, capsys):
    monkeypatch.setattr(td, "legenden_namen", lambda: {})
    with pytest.raises(ValueError):
        td.pruefplaetze(td.top_decks(), BEKANNT)
    assert td.main(["--check"]) == 1
    assert "ohne Turnierliste" in capsys.readouterr().out


def test_sett_deck_vollstaendig_mit_tests():
    """Lieferzusage von #87: jede Karte des Sett-Decks hat Verhaltenstests (für den Datenstand der Ratsche)."""
    decks = td.pruefplaetze(td.top_decks(), BEKANNT)
    if td.datenstand(decks) != td.RATSCHE_STAND:
        pytest.skip("Datenstand geändert: Ausgangswert neu bestimmen")
    sett = next(d for d in decks if d["matrix"] == "SETT")
    assert all(c in TESTS for c in sett["plaetze"]), sorted(c for c in sett["plaetze"] if c not in TESTS)


def test_kennzahl_zaehlt_kopien():
    decks = [{"matrix": "X", "legende": "L", "plaetze": {"A": 3, "B": 1, "C": 2}}]
    erg = {"A": {"status": "korrekt"}, "B": {"status": "falsch"}, "C": {"status": "ohne Test"},
           "Extra": {"status": "korrekt"}}                       # nicht im Deck: zählt nicht mit
    z = td.kennzahl(decks, erg)
    assert (z["plaetze"], z["geprueft"], z["korrekt"]) == (6, 4, 3)
    assert (z["karten"], z["karten_korrekt"], z["karten_geprueft"]) == (3, 1, 2)


def test_lauf_status(monkeypatch):
    def gut():
        pass

    def schlecht():
        assert False, "kaputt"

    def nackt():
        raise AssertionError    # wie ein assert ohne Meldung außerhalb von pytest (dort schreibt pytest sie um)

    def kracht():
        raise RuntimeError("Engine kennt das nicht")

    def haengt():
        time.sleep(2)
    monkeypatch.setattr(td, "ZEITGRENZE", 0.2)
    for name, fns in {"Gut": [gut], "Schlecht": [gut, schlecht], "Nackt": [nackt], "Kracht": [kracht],
                      "Haengt": [haengt]}.items():
        monkeypatch.setitem(TESTS, f"Karte {name}", fns)
    erg = td.lauf({"Karte Gut", "Karte Schlecht", "Karte Nackt", "Karte Kracht", "Karte Haengt", "Karte Ohne"})
    assert erg["Karte Gut"]["status"] == "korrekt"
    assert erg["Karte Schlecht"]["status"] == "falsch" and "kaputt" in erg["Karte Schlecht"]["grund"]
    assert erg["Karte Nackt"]["status"] == "falsch" and "Zeile" in erg["Karte Nackt"]["grund"]
    assert erg["Karte Kracht"]["status"] == "absturz" and "RuntimeError" in erg["Karte Kracht"]["grund"]
    assert erg["Karte Haengt"]["status"] == "absturz" and "Zeitgrenze" in erg["Karte Haengt"]["grund"]
    assert erg["Karte Ohne"]["status"] == "ohne Test"


def _falscher_lauf(falsch: set):
    def lauf(namen, nur=None):
        return {n: {"status": "falsch" if n in falsch else "korrekt", "tests": 1, "grund": "x" if n in falsch else ""}
                for n in namen}
    return lauf


def test_check_regeln(monkeypatch):
    decks = td.pruefplaetze(td.top_decks(), BEKANNT)
    monkeypatch.setattr(td, "RATSCHE_STAND", td.datenstand(decks))
    monkeypatch.setattr(td, "lauf", _falscher_lauf(set()))
    assert td.main(["--check"]) == 0
    monkeypatch.setattr(td, "lauf", _falscher_lauf({td.PRUEF_KORREKT[0]}))
    assert td.main(["--check"]) == 1, "verlorene Prüfset-Karte nicht gemeldet"
    monkeypatch.setattr(td, "lauf", _falscher_lauf(set()))
    monkeypatch.setattr(td, "MIN_KORREKT", 10 ** 6)
    assert td.main(["--check"]) == 1, "Untergrenze nicht geprüft"
    monkeypatch.setattr(td, "RATSCHE_STAND", "anderer-stand")
    assert td.main(["--check"]) == 0, "Untergrenze trotz geändertem Datenstand angewendet"
    monkeypatch.setattr(td, "lauf", _falscher_lauf({td.PRUEF_KORREKT[0]}))
    assert td.main(["--check"]) == 1, "PRUEF_KORREKT muss auch bei geändertem Datenstand gelten"


def test_pruefset_namen_sind_echte_karten():
    assert set(TESTS) <= BEKANNT, sorted(set(TESTS) - BEKANNT)
    assert set(td.PRUEF_KORREKT) <= set(TESTS), sorted(set(td.PRUEF_KORREKT) - set(TESTS))


def test_ratsche_ist_erfuellt():
    """Wie in der CI: die beim Ausgangswert korrekten Karten bestehen weiter."""
    erg = td.lauf(set(td.PRUEF_KORREKT))
    assert all(erg[n]["status"] == "korrekt" for n in td.PRUEF_KORREKT), \
        {n: erg[n]["grund"] for n in td.PRUEF_KORREKT if erg[n]["status"] != "korrekt"}
