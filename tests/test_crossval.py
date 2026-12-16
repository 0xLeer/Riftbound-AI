"""Tests für die Rechenteile der Kreuzvalidierung (scripts/crossval.py), ohne Simulation."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import crossval  # noqa: E402


def test_fit_findet_steigung():
    X = [[0.1], [-0.2], [0.3], [0.05]]
    y = [0.5 * x[0] for x in X]
    assert crossval.fit(X, y, [1, 2, 3, 4])[0] == pytest.approx(0.5)


def test_fit_zwei_merkmale():
    X = [[0.1, 0.0], [0.0, 0.2], [0.1, -0.1], [-0.3, 0.1]]
    y = [0.4 * a + 0.2 * b for a, b in X]
    assert crossval.fit(X, y, [1, 1, 1, 1]) == pytest.approx([0.4, 0.2])


def test_loo_kennt_eigenes_matchup_nicht():
    # Ausreißer bei i=0: Die Vorhersage für i=0 darf ihn nicht kennen.
    feats = [[0.1], [0.1], [0.1], [0.1]]
    y = [0.4, 0.05, 0.05, 0.05]
    pred = crossval.loo_predict(feats, y, [1, 1, 1, 1])
    assert pred[0] == pytest.approx(0.05)


def test_evaluate_perfekte_simulation_schlaegt_50():
    rows = {k: {"overall": {"wr": 50, "n": 1000}} for k in "ABCD"}
    real = {("A", "B"): 0.6, ("A", "C"): 0.45, ("A", "D"): 0.55, ("B", "C"): 0.4, ("B", "D"): 0.52, ("C", "D"): 0.62}
    mu, sim = {}, {}
    for (a, b), v in real.items():
        mu[(a, b)], mu[(b, a)] = (v, 100), (1 - v, 100)
        sim[(a, b)], sim[(b, a)] = 0.5 + 2 * (v - 0.5), 0.5 - 2 * (v - 0.5)  # streut doppelt so stark
    ev = crossval.evaluate(list(real), sim, rows, mu)
    m = ev["modelle"]
    assert m["50 %"]["skill"] == pytest.approx(0.0)
    assert m["Simulation"]["skill"] == pytest.approx(1.0)
    assert m["Simulation"]["gewichte"][0] == pytest.approx(0.5)
    assert m["Simulation"]["favorit"] == pytest.approx(1.0)
