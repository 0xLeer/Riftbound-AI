"""Rundenturnier: automatisch gebaute Decks aller Legenden gegeneinander.

Aufruf:  python scripts/run_tournament.py --games 40
Ergebnis: results/tierlist.md und results/matrix.csv
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.bots import GreedyBot  # noqa: E402
from riftbound.cards import coverage_report, load_cards  # noqa: E402
from riftbound.decks import auto_deck, legends  # noqa: E402
from riftbound.sim import round_robin  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40, help="Partien pro Paarung")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    cards = load_cards()
    print(coverage_report(cards))

    rng = random.Random(args.seed)
    decks, seen = [], set()
    for leg in legends(cards):
        if leg.champion in seen:
            continue
        d = auto_deck(cards, leg, rng)
        if d and not d.validate():
            decks.append(d)
            seen.add(leg.champion)
    print(f"{len(decks)} spielbare Decks gebaut")

    t = time.time()
    matrix, results = round_robin(decks, GreedyBot, games=args.games, seed=args.seed)
    dur = time.time() - t
    total_games = sum(r.games for r in results)
    first = sum(r.first_player_wins for r in results) / total_games
    draws = sum(r.draws for r in results) / total_games
    turns = statistics.mean(t for r in results for t in r.turns)

    avg = [(statistics.mean(row[:i] + row[i + 1:]), d) for i, (row, d) in enumerate(zip(matrix, decks))]
    avg.sort(key=lambda x: -x[0])

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    with open(out / "matrix.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([""] + [d.name for d in decks])
        for d, row in zip(decks, matrix):
            w.writerow([d.name] + [f"{x:.2f}" for x in row])

    lines = [
        "# Riftbound AI – Tierliste (Engine v0.1, nur Einheiten, GreedyBot gegen GreedyBot)",
        "",
        f"{total_games} Partien in {dur:.0f} s, {args.games} pro Paarung. "
        f"Startspieler gewinnt {first:.0%}, Unentschieden {draws:.0%}, "
        f"Ø {turns:.1f} Züge pro Partie.",
        "",
        "| Rang | Deck | Domänen | Champion | Ø Siegquote |",
        "|---|---|---|---|---|",
    ]
    for rank, (wr, d) in enumerate(avg, 1):
        lines.append(f"| {rank} | {d.legend.name} | {'/'.join(d.domains)} | {d.champion.name} | {wr:.0%} |")
    (out / "tierlist.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12 + 8]))


if __name__ == "__main__":
    main()
