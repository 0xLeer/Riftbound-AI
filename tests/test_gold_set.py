"""Gold-Set (#50): Auswahl, Prüfskript und Spieltisch."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import gold_set  # noqa: E402
from gold.auswahl import BEKANNT, ZURUECK, auswahl  # noqa: E402
from gold.harness import Tisch, karte  # noqa: E402
from gold.karten import GOLD  # noqa: E402


def test_auswahl_60_karten_je_20_aus_drei_sets():
    a = auswahl()
    assert len(a) == 60 and len({n for _, n, _ in a}) == 60
    for s in (*BEKANNT, ZURUECK):
        assert sum(1 for x, _, _ in a if x == s) == 20
    assert auswahl() == a, "reproduzierbar"


def test_jede_gold_karte_hat_genau_einen_test():
    assert sorted(e["name"] for e in GOLD) == sorted(n for _, n, _ in auswahl())
    for e in GOLD:
        assert karte(e["name"]).set_id == e["set"]


def test_tisch_ist_kontrolliert():
    t = Tisch()
    assert t.hand(0) == [] and t.bereite_runen(0) == 18 and t.punkte(0) == 0
    assert not any(lg.active for lg in t.g.legends)


def test_check_haelt_untergrenze(monkeypatch):
    assert gold_set.main(["--check"]) == 0
    monkeypatch.setattr(gold_set, "MIN_GOLD", {"bekannt": 41, "zurueckgehalten": 0})
    assert gold_set.main(["--check"]) == 1
