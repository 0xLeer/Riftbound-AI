"""Schneller Realitätscheck: simulierte Siegquote pro Legende vs. echte Platzierungen.

Jede Turnierliste spielt N Partien gegen zufällige andere Listen.
Aufruf:  python scripts/validate.py --games 60
"""
from __future__ import annotations

import argparse
import random
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from multiprocessing import Pool  # noqa: E402

from riftbound.bots import GreedyBot, LookaheadBot  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402
from riftbound.engine import Game  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402
from run_meta import canon, real_percentiles, spearman  # noqa: E402


BOTS = {"greedy": lambda s: GreedyBot(), "lookahead": lambda s: LookaheadBot(seed=s)}
_DECKS = None


def _init():
    global _DECKS
    _DECKS = load_meta_decks(load_cards())[0]


def _deck_job(args):
    i, games, seed, bot = args
    rng = random.Random(seed * 100_003 + i)
    d = _DECKS[i]
    w = n = 0
    for _ in range(games):
        o = rng.choice(_DECKS)
        s = rng.randrange(10**9)
        r = Game(d, o, seed=s).play([BOTS[bot](s), BOTS[bot](s + 1)])
        if r in (0, 1):
            n += 1
            w += (r == 0)
    return canon(d.legend.name), w, n


def real_winrate_corr(sim: dict, min_matches: int = 300):
    import json
    import re
    path = ROOT / "data" / "winrate_matrix.json"
    if not path.exists():
        return float("nan"), 0
    d = json.loads(path.read_text(encoding="utf-8"))
    real = {re.sub(r"[^a-z0-9]", "", r["name"].lower()): (r["overall"]["wr"], r["overall"]["n"]) for r in d["rows"]}

    def match(k):
        if k.startswith("masteryiwujubladesman"):
            return "masteryi"
        if k.startswith("masteryiwujumaster"):
            return "masteryi2"
        return next((rk for rk in real if not rk.startswith("masteryi") and k.startswith(rk)), None)
    pairs = [(k, match(k)) for k in sim]
    pairs = [(k, m) for k, m in pairs if m in real and real[m][1] >= min_matches]
    if len(pairs) < 4:
        return float("nan"), 0
    return spearman([sim[k] for k, _ in pairs], [real[m][0] for _, m in pairs]), len(pairs)


def run(games: int, seed: int = 1, bot: str = "greedy", procs: int = 2, verbose: bool = True):
    _init()
    t = time.time()
    with Pool(procs, initializer=_init) as pool:
        res = pool.map(_deck_job, [(i, games, seed, bot) for i in range(len(_DECKS))], chunksize=1)
    wins = defaultdict(lambda: [0, 0])
    for k, w, n in res:
        wins[k][0] += w
        wins[k][1] += n
    real = real_percentiles(ROOT / "data" / "meta_rows.json")
    sim = {k: w / n for k, (w, n) in wins.items() if n}
    common = [k for k in sim if k in real and real[k][1] >= 30]
    rho = spearman([sim[k] for k in common], [-real[k][0] for k in common])
    # Zweiter, genauerer Maßstab: echte Siegquoten aus der Winrate-Matrix
    rho_wr, n_wr = real_winrate_corr(sim)
    if verbose:
        if n_wr:
            print(f"Spearman gegen echte Siegquoten (Winrate-Matrix): {rho_wr:+.2f} über {n_wr} Legenden")
        print(f"Bot {bot}: {sum(n for _, n in wins.values())} Partien in {time.time() - t:.0f}s")
        for k in sorted(common, key=lambda k: -sim[k]):
            print(f"  {k:40s} sim {sim[k]:.0%}  echt {real[k][0]:.0%} ({real[k][1]})")
        print(f"Spearman: {rho:+.2f} über {len(common)} Legenden")
    return rho, sim


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=60)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--bot", choices=list(BOTS), default="greedy")
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    run(a.games, a.seed, a.bot, a.procs)
