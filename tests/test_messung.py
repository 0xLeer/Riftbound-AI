import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from messung import parse_crossval, parse_matchups, parse_validate, pruefe_uebernahme  # noqa: E402

MATCHUPS = """165 Matchups, 6600 Partien in 1200s (lookahead)
Matchup-Korrelation (Pearson): +0.22   mittlerer Fehler: 22.2%   (Rauschen der echten Daten: 5.6%)
Korrelation 'Siegquote gegen das Feld': +0.41
"""
VALIDATE = """Spearman gegen echte Siegquoten (Winrate-Matrix): +0.39 über 24 Legenden
Bot lookahead: 9600 Partien in 1800s
Spearman: +0.30 über 20 Legenden
"""
CROSSVAL = """Seed 1: 165 Matchups, 19532 echte Partien (Matchup-r der Simulation +0.22)
  50 %                   Skill   +0.0%   Fehler  14.1 Pkt.   Favorit richtig 0%
  Stärke                 Skill   +0.7%   Fehler  14.0 Pkt.   Favorit richtig 55%
  Stärke + Simulation    Skill   +1.4%   Fehler  14.0 Pkt.   Favorit richtig 57%
  (erreichbar)           Skill  +65.0%   Rauschen   5.6 Pkt.
Seed 2: 165 Matchups, 19532 echte Partien (Matchup-r der Simulation +0.21)
  Stärke                 Skill   -0.7%   Fehler  14.2 Pkt.   Favorit richtig 54%
"""


def test_parser():
    assert parse_matchups(MATCHUPS) == {"matchup_r": 0.22, "mae": 22.2, "feld_r": 0.41}
    assert parse_validate(VALIDATE) == {"spearman": 0.39}
    cv = parse_crossval(CROSSVAL)
    assert cv["1"]["Stärke + Simulation"] == 0.014
    assert cv["2"] == {"Stärke": -0.007}
    assert "(erreichbar)" not in cv["1"]


def _m(r=0.22, mae=22.2, feld=0.41, sp=0.39, cv=0.014):
    s = {"matchup_r": r, "mae": mae, "feld_r": feld, "spearman": sp}
    return {"seeds": {"1": dict(s), "2": dict(s)}, "crossval": {"1": {"Stärke + Simulation": cv}}}


def test_innerhalb_toleranz_ist_uebernehmbar():
    assert pruefe_uebernahme(_m(), _m(r=0.19, mae=22.7, feld=0.38, sp=0.36, cv=-0.016)) == []


def test_zu_viel_verschlechterung_wird_gemeldet():
    fehler = pruefe_uebernahme(_m(), _m(r=0.18, mae=22.8))
    assert any("matchup_r" in f for f in fehler)
    assert any("MAE" in f for f in fehler)
    assert len(fehler) == 4  # beide Seeds


def test_crossval_wird_geprueft_wenn_gemessen():
    assert pruefe_uebernahme(_m(), _m(cv=-0.02))
    neu = _m()
    neu["crossval"] = None
    assert pruefe_uebernahme(_m(), neu) == []
