"""Komplette Messung nach Skill `sim-verbessern` in einem Aufruf.

Führt matchups.py und validate.py für Seed 1 und 2 sowie crossval.py aus und druckt eine
Zusammenfassung. Standard ist die Messbasis mit dem LookaheadBot (40 Partien, #37);
--schnell misst mit dem GreedyBot (100 Partien) als Vorprüfung in ca. 2 Minuten.

Dauer mit LookaheadBot auf 4 Kernen: ca. 20 Min. matchups + 30 Min. validate je Seed,
plus ca. 40 Min. crossval, zusammen gut 2,5 Stunden. --ohne-crossval spart die 40 Min.

Aufruf:  python scripts/messung.py [--schnell] [--ohne-crossval] [--procs 4]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(args: list[str]) -> str:
    out = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(out.stderr)
    return out.stdout


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--schnell", action="store_true", help="GreedyBot, 100 Partien (Vorprüfung)")
    ap.add_argument("--ohne-crossval", action="store_true")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    bot, games, vgames = ("greedy", 100, 40) if a.schnell else ("lookahead", 40, 40)
    common = ["--procs", str(a.procs), "--bot", bot]
    lines = []
    for seed in (1, 2):
        mu = run(["scripts/matchups.py", "--games", str(games), "--legends", "24", "--seed", str(seed), *common])
        va = run(["scripts/validate.py", "--games", str(vgames), "--seed", str(seed), *common])
        mline = [l for l in mu.splitlines() if "Matchup-Korrelation" in l or "Feld" in l]
        vline = [l for l in va.splitlines() if "Winrate-Matrix" in l]
        lines.append(f"Seed {seed}: " + " | ".join(l.split("(Rauschen")[0].strip() for l in mline + vline))
        print(lines[-1], flush=True)
    if not a.ohne_crossval:
        cv = run(["scripts/crossval.py", "--games", str(games), "--legends", "24", "--seed", "1", "2", *common])
        for l in cv.splitlines():
            if l.startswith("Seed") or "Stärke" in l or "Simulation " in l:
                print(l)
    subprocess.run(["git", "checkout", "-q", "results/"], cwd=ROOT)


if __name__ == "__main__":
    main()
