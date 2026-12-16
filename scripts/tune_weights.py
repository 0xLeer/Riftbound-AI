"""Bewertungsgewichte des LookaheadBots per Self-Play abstimmen (#42, Schritt 3).

Ein Kandidat (LookaheadBot mit geänderten Gewichten) spielt gegen den bisher besten LookaheadBot.
Beide Seiten bekommen zufällige Meta-Decks, jedes Deckpaar wird mit vertauschten Sitzen
gespielt, damit nur der Bot den Unterschied macht. Koordinatenweise Suche: jedes Gewicht
wird halbiert und verdoppelt; eine Änderung bleibt, wenn sie mehr als --schwelle gewinnt.

Das Ergebnis macht den Bot nur stärker. Ob die Simulation dadurch treffsicherer wird,
entscheidet danach erst scripts/messung.py.

Aufruf:  python scripts/tune_weights.py [--games 200] [--runden 1] [--procs 4] [--seed 1]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.bots import WEIGHTS, LookaheadBot  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402
from riftbound.engine import Game  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402

_DECKS = None


def _init():
    global _DECKS
    _DECKS, _ = load_meta_decks(load_cards())


def _job(args):
    """Ein Deckpaar, zweimal mit vertauschten Sitzen. Rückgabe: Siege des Kandidaten, Partien."""
    weights, base, seed = args
    rng = random.Random(seed)
    da, db = rng.choice(_DECKS), rng.choice(_DECKS)
    s = rng.randrange(10**9)
    wins = n = 0
    for cand_seat in (0, 1):
        bots = [LookaheadBot(seed=s, weights=base), LookaheadBot(seed=s + 1, weights=base)]
        bots[cand_seat] = LookaheadBot(seed=s + cand_seat, weights=weights)
        r = Game(da, db, seed=s).play(bots)
        if r in (0, 1):
            n += 1
            wins += r == cand_seat
    return wins, n


def score(pool, weights, base, games, seed):
    res = pool.map(_job, [(weights, base, seed * 100_003 + k) for k in range(games // 2)], chunksize=2)
    w = sum(r[0] for r in res)
    n = sum(r[1] for r in res)
    return w / n if n else 0.5


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=200)
    ap.add_argument("--runden", type=int, default=1)
    ap.add_argument("--schwelle", type=float, default=0.53)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    best = dict(WEIGHTS)
    seed = a.seed
    with Pool(a.procs, initializer=_init) as pool:
        for rnd in range(a.runden):
            for key in WEIGHTS:
                for f in (0.5, 2.0):
                    cand = {**best, key: round(best[key] * f, 4)}
                    seed += 1
                    q = score(pool, cand, best, a.games, seed)
                    keep = q > a.schwelle
                    print(f"Runde {rnd + 1}: {key} {best[key]} -> {cand[key]}: {q:.1%}"
                          + ("  übernommen" if keep else ""), flush=True)
                    if keep:
                        best = cand
                        break
    print("Gewichte:", json.dumps(best))


if __name__ == "__main__":
    main()
