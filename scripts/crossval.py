"""Kreuzvalidierte Matchup-Vorhersage: Hilft die Simulation, echte Matchups vorherzusagen?

Für jedes echte Matchup (a, b) aus `matchups.py` wird die echte Siegquote vorhergesagt,
ohne dieses Matchup selbst zu kennen (Leave-one-out):

  * "50 %"                 pauschal 50 % (Maßstab)
  * "Stärke"               aus den übrigen echten Daten: Gesamt-Siegquote von a und b, jeweils
                           ohne die Partien a gegen b, Gewicht aus den übrigen Matchups geschätzt
  * "Simulation"           simulierte Siegquote, auf den übrigen Matchups kalibriert (Steigung)
  * "Stärke + Simulation"  beides zusammen; zeigt, ob die Simulation über die echten
                           Daten hinaus etwas beiträgt

Gütemaß: mittlerer quadratischer Fehler, gewichtet mit der Zahl echter Partien.
Skill = 1 - Fehler(Modell) / Fehler(50 %). Skill > 0 heißt: besser als pauschal 50 %.
Das Zufallsrauschen der echten Siegquoten setzt eine Obergrenze ("erreichbar").

Aufruf:  python scripts/crossval.py --games 100 --legends 24 --seed 1 --procs 4
         (mehrere Seeds: --seed 1 2)
Ausgabe: results/crossval.md, results/crossval.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import matchups  # noqa: E402

MODELS = ["50 %", "Stärke", "Simulation", "Stärke + Simulation"]


def strength_excl(rows: dict, mu: dict, a: str, b: str) -> float:
    """Gesamt-Siegquote von a ohne die Partien gegen b, zentriert auf 0."""
    o = rows[a]["overall"]
    wr_ab, n_ab = mu.get((a, b), (0.0, 0))
    n = o["n"] - n_ab
    return ((o["wr"] / 100) * o["n"] - wr_ab * n_ab) / n - 0.5 if n > 0 else 0.0


def fit(X: list[list[float]], y: list[float], w: list[float]) -> list[float]:
    """Gewichtete kleinste Quadrate ohne Achsenabschnitt (Matchups sind symmetrisch um 50 %)."""
    k = len(X[0]) if X else 0
    if k == 0:
        return []
    A = [[sum(wi * xi[r] * xi[c] for xi, wi in zip(X, w)) for c in range(k)] for r in range(k)]
    v = [sum(wi * xi[r] * yi for xi, yi, wi in zip(X, y, w)) for r in range(k)]
    if k == 1:
        return [v[0] / A[0][0] if A[0][0] else 0.0]
    det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    if abs(det) < 1e-12:
        return [0.0, 0.0]
    return [(v[0] * A[1][1] - v[1] * A[0][1]) / det, (A[0][0] * v[1] - A[1][0] * v[0]) / det]


def loo_predict(feats: list[list[float]], y: list[float], w: list[float]) -> list[float]:
    """Leave-one-out: Gewichte ohne Matchup i schätzen, dann Matchup i vorhersagen (als Abweichung von 50 %)."""
    out = []
    for i in range(len(y)):
        idx = [j for j in range(len(y)) if j != i]
        beta = fit([feats[j] for j in idx], [y[j] for j in idx], [w[j] for j in idx])
        out.append(sum(b * f for b, f in zip(beta, feats[i])))
    return out


def evaluate(pairs, sim: dict, rows: dict, mu: dict) -> dict:
    pairs = [p for p in pairs if p in sim]
    y = [mu[p][0] - 0.5 for p in pairs]
    w = [mu[p][1] for p in pairs]
    st = [strength_excl(rows, mu, a, b) - strength_excl(rows, mu, b, a) for a, b in pairs]
    sm = [sim[p] - 0.5 for p in pairs]
    feats = {
        "50 %": [[] for _ in pairs],
        "Stärke": [[s] for s in st],
        "Simulation": [[s] for s in sm],
        "Stärke + Simulation": [[s, t] for s, t in zip(st, sm)],
    }
    W = sum(w)

    def mse(pred):
        return sum(wi * (p - yi) ** 2 for p, yi, wi in zip(pred, y, w)) / W

    def hit(pred):
        """Anteil der Matchups (nach Partien gewichtet), in denen der Favorit richtig erkannt wird."""
        num = den = 0.0
        for p, yi, wi in zip(pred, y, w):
            if yi == 0:
                continue
            den += wi
            num += wi * (1.0 if p * yi > 0 else 0.5 if p == 0 else 0.0)
        return num / den if den else float("nan")

    base = mse([0.0] * len(y))
    noise = sum(wi * (yi + 0.5) * (0.5 - yi) / wi for yi, wi in zip(y, w)) / W  # Binomialvarianz, gewichtet
    res = {}
    for name in MODELS:
        pred = [0.0] * len(y) if name == "50 %" else loo_predict(feats[name], y, w)
        full = fit(feats[name], y, w) if feats[name][0] else []
        e = mse(pred)
        res[name] = {"mse": e, "rmse_pkt": 100 * e ** 0.5, "skill": 1 - e / base, "favorit": hit(pred),
                     "gewichte": full}
    return {"n_matchups": len(pairs), "n_partien": W, "modelle": res,
            "erreichbar_skill": 1 - noise / base, "rauschen_rmse_pkt": 100 * noise ** 0.5}


def run(games=100, n_legends=24, seeds=(1,), bot="greedy", procs=4, verbose=True, write=True):
    rows, _, mu = matchups.load_real()
    out = {"games": games, "legends": n_legends, "bot": bot, "seeds": {}}
    t = time.time()
    for seed in seeds:
        r = matchups.run(games, n_legends, bot=bot, procs=procs, seed=seed, verbose=False, write=False)
        ev = evaluate(r["pairs"], r["sim"], rows, mu)
        ev["r_match"] = r["r_match"]
        out["seeds"][str(seed)] = ev
        if verbose:
            print(f"Seed {seed}: {ev['n_matchups']} Matchups, {ev['n_partien']} echte Partien "
                  f"(Matchup-r der Simulation {r['r_match']:+.2f})")
            for name, m in ev["modelle"].items():
                print(f"  {name:22s} Skill {m['skill']:+7.1%}   Fehler {m['rmse_pkt']:5.1f} Pkt.   "
                      f"Favorit richtig {m['favorit']:.0%}")
            print(f"  {'(erreichbar)':22s} Skill {ev['erreichbar_skill']:+7.1%}   "
                  f"Rauschen {ev['rauschen_rmse_pkt']:5.1f} Pkt.")
    if verbose:
        print(f"Dauer {time.time() - t:.0f}s")
    if write:
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results" / "crossval.json").write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                        encoding="utf-8")
        (ROOT / "results" / "crossval.md").write_text(report(out), encoding="utf-8")
    return out


def report(out: dict) -> str:
    seeds = list(out["seeds"])
    any_ev = out["seeds"][seeds[0]]
    L = ["# Kreuzvalidierte Matchup-Vorhersage", "",
         f"{any_ev['n_matchups']} echte Matchups der {out['legends']} meistgespielten Legenden "
         f"({any_ev['n_partien']} echte Partien), {out['games']} simulierte Partien pro Matchup ({out['bot']}). "
         "Jedes Matchup wird ohne seine eigenen echten Daten vorhergesagt (Leave-one-out).", "",
         "Skill = 1 − Fehler(Modell) / Fehler(pauschal 50 %), Fehler nach Partien gewichtet. "
         "**Skill > 0 heißt besser als 50 %.** \"Erreichbar\" ist die Grenze, die das Zufallsrauschen "
         "der echten Siegquoten zulässt.", "",
         "| Modell | " + " | ".join(f"Skill Seed {s}" for s in seeds) + " | "
         + " | ".join(f"Fehler Seed {s}" for s in seeds) + " | Favorit richtig |",
         "|---|" + "---|" * (2 * len(seeds) + 1)]
    for name in MODELS:
        ms = [out["seeds"][s]["modelle"][name] for s in seeds]
        L.append(f"| {name} | " + " | ".join(f"{m['skill']:+.1%}" for m in ms) + " | "
                 + " | ".join(f"{m['rmse_pkt']:.1f} Pkt." for m in ms) + " | "
                 + " / ".join(f"{m['favorit']:.0%}" for m in ms) + " |")
    L.append("| (erreichbar) | " + " | ".join(f"{out['seeds'][s]['erreichbar_skill']:+.1%}" for s in seeds)
             + " | " + " | ".join(f"{out['seeds'][s]['rauschen_rmse_pkt']:.1f} Pkt." for s in seeds) + " | |")
    L += ["", "## Lesart", "",
          "* **Simulation** gegen **50 %**: Hat die Simulation allein Vorhersagekraft?",
          "* **Stärke + Simulation** gegen **Stärke**: Trägt die Simulation etwas bei, das die echten "
          "Gesamt-Siegquoten nicht schon wissen? Erst dann ist sie für Matchup-Fragen nützlich.",
          "* Unterschiede zwischen den Seeds zeigen das Rauschen der Simulation.", ""]
    return "\n".join(L)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=100)
    ap.add_argument("--legends", type=int, default=24)
    ap.add_argument("--bot", choices=list(matchups.BOTS), default="greedy")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--seed", type=int, nargs="+", default=[1])
    a = ap.parse_args()
    run(a.games, a.legends, seeds=a.seed, bot=a.bot, procs=a.procs)
