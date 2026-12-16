"""Matchup-Validierung: simulierte gegen echte Siegquoten je Legenden-Paarung.

Echte Daten: data/winrate_matrix.json (riftdecks.com, Partien aus Turnieren).
Für jedes Paar häufig gespielter Legenden mit genug echten Partien spielt die
Simulation N Partien zwischen zufälligen Turnierlisten beider Legenden
(abwechselnd mit Anzug). Ausgabe:
  * Korrelation und mittlerer absoluter Fehler über alle Matchups
  * Korrelation der daraus berechneten "Siegquote gegen das Feld"
  * results/matchup_validation.md und results/sim_matrix.json

Aufruf:  python scripts/matchups.py --games 40 --legends 20 --bot greedy
"""
from __future__ import annotations

import argparse
import json
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.bots import GreedyBot, LookaheadBot  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402
from riftbound.engine import Game  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402

BOTS = {"greedy": lambda s: GreedyBot(), "lookahead": lambda s: LookaheadBot(seed=s)}


def matrix_key(legend_name: str) -> str:
    """'Kai'Sa - Daughter of the Void' -> 'KAI'SA'; Master Yi hat zwei Legenden."""
    if legend_name.startswith("Master Yi - Wuju Master"):
        return "MASTER YI #2"
    champ = re.split(r" - |, ", legend_name)[0]
    k = champ.upper().replace(" IV", "IV").replace("'", "'")
    return re.sub(r"[^A-Z' #0-9]", "", k).replace("REK'SAI", "REKSAI").replace("KHA'ZIX", "KHAZIX") \
        .replace("K'SANTE", "KSANTE").replace("JARVAN IV", "JARVANIV").replace("JARVANIV", "JARVANIV")


def load_real():
    d = json.loads((ROOT / "data" / "winrate_matrix.json").read_text(encoding="utf-8"))
    H = d["header"]
    rows = {r["name"]: r for r in d["rows"]}
    total = sum(r["overall"]["n"] for r in d["rows"])
    share = {r["name"]: r["overall"]["n"] / total for r in d["rows"]}
    mu = {}
    for a, r in rows.items():
        for j, b in enumerate(H):
            c = r["vs"][j]
            if c and c.get("n"):
                mu[(a, b)] = (c["wr"] / 100, c["n"])
    return rows, share, mu


_DECKS = None


def _init():
    global _DECKS
    decks, _ = load_meta_decks(load_cards())
    by = defaultdict(list)
    for d in decks:
        by[matrix_key(d.legend.name)].append(d)
    _DECKS = by


def _job(args):
    a, b, games, seed, bot = args
    rng = random.Random(seed)
    wins = n = 0
    for g in range(games):
        da, db = rng.choice(_DECKS[a]), rng.choice(_DECKS[b])
        s = rng.randrange(10**9)
        if g % 2 == 0:
            r = Game(da, db, seed=s).play([BOTS[bot](s), BOTS[bot](s + 1)])
            win = r == 0
        else:
            r = Game(db, da, seed=s).play([BOTS[bot](s), BOTS[bot](s + 1)])
            win = r == 1
        if r in (0, 1):
            n += 1
            wins += win
    return a, b, wins, n


def pearson(x, y):
    mx, my = statistics.mean(x), statistics.mean(y)
    sx = sum((a - mx) ** 2 for a in x) ** 0.5
    sy = sum((b - my) ** 2 for b in y) ** 0.5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy) if sx and sy else 0.0


def run(games=40, n_legends=20, min_real=30, bot="greedy", procs=2, seed=1, verbose=True, write=True):
    _init()
    rows, share, mu = load_real()
    legends = [k for k in sorted(rows, key=lambda k: -rows[k]["overall"]["n"]) if k in _DECKS][:n_legends]
    pairs = [(a, b) for i, a in enumerate(legends) for b in legends[i + 1:] if mu.get((a, b), (0, 0))[1] >= min_real]
    t = time.time()
    with Pool(procs, initializer=_init) as pool:
        res = pool.map(_job, [(a, b, games, seed * 7919 + i, bot) for i, (a, b) in enumerate(pairs)], chunksize=1)
    sim = {}
    for a, b, w, n in res:
        if n:
            sim[(a, b)] = w / n
            sim[(b, a)] = 1 - w / n
    xs = [sim[p] for p in pairs if p in sim]
    ys = [mu[p][0] for p in pairs if p in sim]
    ns = [mu[p][1] for p in pairs if p in sim]
    r_match = pearson(xs, ys)
    mae = sum(abs(x - y) * n for x, y, n in zip(xs, ys, ns)) / sum(ns)
    # Sampling-Rauschen der echten Daten (Binomial) als Vergleich
    noise = sum(((y * (1 - y) / n) ** 0.5) * n for y, n in zip(ys, ns)) / sum(ns)

    # "Siegquote gegen das Feld" aus der simulierten Matrix (nur diese Legenden, echte Anteile)
    def field(get):
        out = {}
        for a in legends:
            num = den = 0.0
            for b in legends:
                w = 0.5 if a == b else get(a, b)
                if w is None:
                    continue
                num += share[b] * w
                den += share[b]
            out[a] = num / den
        return out
    sim_field = field(lambda a, b: sim.get((a, b)))
    real_field = field(lambda a, b: mu.get((a, b), (None,))[0])
    r_field = pearson([sim_field[k] for k in legends], [real_field[k] for k in legends])
    if verbose:
        print(f"{len(pairs)} Matchups, {sum(n for *_, n in res)} Partien in {time.time() - t:.0f}s ({bot})")
        print(f"Matchup-Korrelation (Pearson): {r_match:+.2f}   mittlerer Fehler: {mae:.1%}   "
              f"(Rauschen der echten Daten: {noise:.1%})")
        print(f"Korrelation 'Siegquote gegen das Feld': {r_field:+.2f}")
    if write:
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results" / "sim_matrix.json").write_text(json.dumps(
            {"legends": legends, "sim": {f"{a}|{b}": v for (a, b), v in sim.items()},
             "games": games, "bot": bot}, ensure_ascii=False), encoding="utf-8")
        worst = sorted(((abs(sim[p] - mu[p][0]), p) for p in pairs if p in sim), reverse=True)[:25]
        L = ["# Matchup-Validierung", "",
             f"{len(pairs)} Matchups der {len(legends)} meistgespielten Legenden, {games} simulierte Partien pro "
             f"Matchup ({bot}).", "",
             f"* Korrelation simulierte vs. echte Matchup-Siegquote: **{r_match:+.2f}**",
             f"* Mittlerer absoluter Fehler: **{mae:.1%}** (allein das Zufallsrauschen der echten Daten: {noise:.1%})",
             f"* Korrelation der Siegquote gegen das Feld: **{r_field:+.2f}**", "",
             "## Siegquote gegen das Feld", "", "| Legende | Simulation | Echt |", "|---|---|---|"]
        for k in sorted(legends, key=lambda k: -real_field[k]):
            L.append(f"| {k.title()} | {sim_field[k]:.0%} | {real_field[k]:.0%} |")
        L += ["", "## Größte Abweichungen", "", "| Matchup | Simulation | Echt | Echte Partien |", "|---|---|---|---|"]
        for _, (a, b) in worst:
            L.append(f"| {a.title()} vs. {b.title()} | {sim[(a, b)]:.0%} | {mu[(a, b)][0]:.0%} | {mu[(a, b)][1]} |")
        (ROOT / "results" / "matchup_validation.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return {"r_match": r_match, "mae": mae, "r_field": r_field, "sim": sim, "pairs": pairs, "legends": legends,
            "sim_field": sim_field, "real_field": real_field}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40)
    ap.add_argument("--legends", type=int, default=20)
    ap.add_argument("--bot", choices=list(BOTS), default="greedy")
    ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    run(a.games, a.legends, bot=a.bot, procs=a.procs, seed=a.seed)
