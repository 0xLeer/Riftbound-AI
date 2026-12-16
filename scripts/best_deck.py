"""Welche Legende hat die höchste Siegchance gegen das aktuelle Meta-Feld?

Grundlage sind echte Partien (data/winrate_matrix.json, riftdecks.com,
Radiance nach dem Bann): Siegquote jeder Legende gegen jede andere.

Erwartete Siegquote gegen das Feld:
    E[L] = Summe über Gegner j von  Anteil_j * Siegquote(L gegen j)
Kleine Matchup-Stichproben werden zur Gesamt-Siegquote von L hin geschrumpft
(Bayes, Gewicht PRIOR Partien), Spiegelmatches zählen 50 %.
Unsicherheit: 90-%-Intervall per Bootstrap über die Matchup-Daten.
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIOR = 20


def load():
    d = json.loads((ROOT / "data" / "winrate_matrix.json").read_text(encoding="utf-8"))
    H = d["header"]
    rows = {r["name"]: r for r in d["rows"]}
    total = sum(r["overall"]["n"] for r in d["rows"])
    share = {r["name"]: r["overall"]["n"] / total for r in d["rows"]}
    return d, H, rows, share


def expected(H, rows, share, rng=None):
    out = {}
    for L, r in rows.items():
        ov = r["overall"]["wr"] / 100
        e = 0.0
        for j, opp in enumerate(H):
            cell = r["vs"][j]
            if opp == L or cell is None:
                wr = 0.5
            else:
                n = cell.get("n", 0)
                w = cell["wr"] / 100
                if rng is not None and n:
                    w = sum(rng.random() < w for _ in range(n)) / n   # Bootstrap
                wr = (w * n + ov * PRIOR) / (n + PRIOR)
            e += share.get(opp, 0) * wr
        out[L] = e / sum(share.get(o, 0) for o in H)
    return out


def main(min_matches: int = 300, boots: int = 200):
    d, H, rows, share = load()
    base = expected(H, rows, share)
    rng = random.Random(1)
    samples = {L: [] for L in rows}
    for _ in range(boots):
        e = expected(H, rows, share, rng)
        for L in rows:
            samples[L].append(e[L])
    ranking = sorted((L for L in rows if rows[L]["overall"]["n"] >= min_matches), key=lambda L: -base[L])
    lines = ["| Rang | Legende | Erwartete Siegquote vs. Feld | 90-%-Intervall | Gesamt-Siegquote | Partien | Meta-Anteil |",
             "|---|---|---|---|---|---|---|"]
    for i, L in enumerate(ranking, 1):
        s = sorted(samples[L])
        lo, hi = s[int(0.05 * len(s))], s[int(0.95 * len(s)) - 1]
        lines.append(f"| {i} | {L.title()} | {base[L]:.1%} | {lo:.1%} – {hi:.1%} | {rows[L]['overall']['wr']}% | "
                     f"{rows[L]['overall']['n']} | {share[L]:.1%} |")
    # Wie oft liegt jede Legende im Bootstrap auf Platz 1?
    wins = {L: 0 for L in ranking}
    for b in range(boots):
        best = max(ranking, key=lambda L: samples[L][b])
        wins[best] += 1
    return base, ranking, lines, wins, H, rows, share


if __name__ == "__main__":
    base, ranking, lines, wins, H, rows, share = main()
    print("\n".join(lines[:22]))
    print("Platz 1 im Bootstrap:", {k.title(): f"{v / 2:.0f}%" for k, v in sorted(wins.items(), key=lambda x: -x[1]) if v})
