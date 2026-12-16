"""Komplette Messung nach Skill `sim-verbessern` in einem Aufruf.

Führt matchups.py und validate.py für Seed 1 und 2 sowie crossval.py aus, druckt eine
Zusammenfassung und schreibt die Werte mit Commit-Hash nach results/messung_<hash>.json.
Standard ist die Messbasis mit dem LookaheadBot (40 Partien, #37); --schnell misst mit dem
GreedyBot (100 Partien) als Vorprüfung in ca. 2 Minuten und schreibt keine Datei.

Regeln (CLAUDE.md):
- Gemessen wird nur ein committeter Stand: riftbound/, scripts/ und data/ müssen sauber sein,
  sonst gehört der Hash nicht zum gemessenen Code.
- Die erste Messung zählt: Gibt es results/messung_<hash>.json schon, bricht das Skript ab.
- Mit --basis results/messung_<ausgangshash>.json prüft es die Übernahmeregel
  (keine Korrelation mehr als 0,03 schlechter, MAE höchstens 0,5 Pkt. schlechter, je Seed).
  Die Basis wird vor dem Messen geladen und auf Vergleichbarkeit geprüft.
  --vergleiche BASIS.json NEU.json vergleicht zwei vorhandene Messdateien ohne neue Messung.

Dauer mit LookaheadBot auf 4 Kernen: ca. 20 Min. matchups + 30 Min. validate je Seed,
plus ca. 40 Min. crossval, zusammen gut 2,5 Stunden. --ohne-crossval spart die 40 Min.

Aufruf:  python scripts/messung.py [--schnell] [--ohne-crossval] [--procs 4] [--basis DATEI]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEEDS = (1, 2)
# Übernahmeregel (Kemal, 17.12.2026): erlaubte Verschlechterung je Seed
TOLERANZ_R = 0.03      # Matchup-r, Feld-r, Spearman, Kreuzvalidierung (Skill als Anteil)
TOLERANZ_MAE = 0.5     # mittlerer Fehler in Prozentpunkten
KORRELATIONEN = ("matchup_r", "feld_r", "spearman")


def run(args: list[str]) -> str:
    out = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(out.stderr)
    return out.stdout


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def _zahl(text: str) -> float:
    return float(text.replace(",", "."))


def parse_matchups(out: str) -> dict:
    """Matchup-r, MAE (Prozentpunkte) und Feld-r aus der Ausgabe von matchups.py."""
    m = re.search(r"Matchup-Korrelation \(Pearson\): ([+-]?[\d.,]+)\s+mittlerer Fehler: ([\d.,]+)%", out)
    f = re.search(r"Korrelation 'Siegquote gegen das Feld': ([+-]?[\d.,]+)", out)
    if not (m and f):
        raise ValueError("Ausgabe von matchups.py nicht erkannt")
    return {"matchup_r": _zahl(m.group(1)), "mae": _zahl(m.group(2)), "feld_r": _zahl(f.group(1))}


def parse_validate(out: str) -> dict:
    """Spearman gegen echte Siegquoten (Winrate-Matrix) aus der Ausgabe von validate.py."""
    s = re.search(r"Spearman gegen echte Siegquoten \(Winrate-Matrix\): ([+-]?[\d.,]+)", out)
    if not s:
        raise ValueError("Ausgabe von validate.py nicht erkannt")
    return {"spearman": _zahl(s.group(1))}


def parse_crossval(out: str) -> dict:
    """Skill je Modell und Seed aus der Ausgabe von crossval.py, z. B. {"1": {"Stärke": 0.007}}."""
    res: dict = {}
    seed = None
    for line in out.splitlines():
        s = re.match(r"Seed (\d+):", line)
        if s:
            seed = s.group(1)
            res[seed] = {}
            continue
        m = re.match(r"\s+(.+?)\s+Skill\s+([+-]?[\d.,]+)%", line)
        if m and seed and not m.group(1).startswith("("):
            res[seed][m.group(1)] = round(_zahl(m.group(2)) / 100, 4)
    return res


def pruefe_uebernahme(basis: dict, neu: dict) -> list[str]:
    """Verstöße gegen die Übernahmeregel (leer = übernehmbar)."""
    fehler = []
    for seed in map(str, SEEDS):
        b, n = basis["seeds"][seed], neu["seeds"][seed]
        for k in KORRELATIONEN:
            if n[k] < b[k] - TOLERANZ_R - 1e-9:
                fehler.append(f"Seed {seed}: {k} {b[k]:+.2f} -> {n[k]:+.2f} (mehr als -{TOLERANZ_R})")
        if n["mae"] > b["mae"] + TOLERANZ_MAE + 1e-9:
            fehler.append(f"Seed {seed}: MAE {b['mae']:.1f} -> {n['mae']:.1f} (mehr als +{TOLERANZ_MAE})")
    cb, cn = basis.get("crossval") or {}, neu.get("crossval") or {}
    for seed in map(str, SEEDS):
        for modell, wert in (cb.get(seed) or {}).items():
            neu_wert = (cn.get(seed) or {}).get(modell)
            if neu_wert is not None and neu_wert < wert - TOLERANZ_R - 1e-9:
                fehler.append(f"Seed {seed}: Crossval {modell} {wert:+.1%} -> {neu_wert:+.1%}")
    return fehler


VERGLEICHBAR = ("bot", "partien_matchups", "partien_validate", "legenden")


def lade_basis(pfad: str, bot: str, games: int, vgames: int) -> dict:
    """Ausgangswert laden und vor dem Messen prüfen, ob er vergleichbar ist."""
    basis = json.loads((ROOT / pfad).read_text(encoding="utf-8"))
    soll = {"bot": bot, "partien_matchups": games, "partien_validate": vgames, "legenden": 24}
    abweichend = [k for k in VERGLEICHBAR if basis.get(k) != soll[k]]
    if abweichend:
        sys.exit(f"Basis nicht vergleichbar (abweichend: {', '.join(abweichend)}).")
    return basis


def berichte(basis: dict, neu: dict) -> bool:
    """Übernahmeregel ausgeben; True = erfüllt."""
    fehler = pruefe_uebernahme(basis, neu)
    if basis.get("crossval") and not neu.get("crossval"):
        print("Hinweis: Kreuzvalidierung nicht gemessen, also nicht geprüft.")
    print(f"Übernahmeregel {basis['commit'][:7]} -> {neu['commit'][:7]}: "
          + ("erfüllt" if not fehler else "VERLETZT"))
    for f in fehler:
        print("  " + f)
    return not fehler


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--schnell", action="store_true", help="GreedyBot, 100 Partien (Vorprüfung, keine Datei)")
    ap.add_argument("--ohne-crossval", action="store_true")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--basis", help="results/messung_<hash>.json des Ausgangswerts: Übernahmeregel prüfen")
    ap.add_argument("--vergleiche", nargs=2, metavar=("BASIS", "NEU"),
                    help="nur zwei vorhandene Messdateien nach der Übernahmeregel vergleichen")
    a = ap.parse_args()
    if a.vergleiche:
        b, n = (json.loads((ROOT / p).read_text(encoding="utf-8")) for p in a.vergleiche)
        lade_basis(a.vergleiche[0], n["bot"], n["partien_matchups"], n["partien_validate"])
        sys.exit(0 if berichte(b, n) else 1)

    commit = git("rev-parse", "--short=7", "HEAD")
    ziel = ROOT / "results" / f"messung_{commit}.json"
    if not a.schnell:
        if git("status", "--porcelain", "--", "riftbound", "scripts", "data"):
            sys.exit("Ungespeicherte Änderungen in riftbound/, scripts/ oder data/. Erst committen, "
                     "damit der Commit-Hash den gemessenen Code beschreibt.")
        if ziel.exists():
            sys.exit(f"{ziel.relative_to(ROOT)} gibt es schon. Die erste Messung zählt, kein Nachmessen.")

    bot, games, vgames = ("greedy", 100, 40) if a.schnell else ("lookahead", 40, 40)
    basis = lade_basis(a.basis, bot, games, vgames) if a.basis else None
    common = ["--procs", str(a.procs), "--bot", bot]
    ergebnis = {"commit": git("rev-parse", "HEAD"), "datum": dt.date.today().isoformat(), "bot": bot,
                "partien_matchups": games, "partien_validate": vgames, "legenden": 24,
                "seeds": {}, "crossval": None}
    for seed in SEEDS:
        mu = run(["scripts/matchups.py", "--games", str(games), "--legends", "24", "--seed", str(seed), *common])
        va = run(["scripts/validate.py", "--games", str(vgames), "--seed", str(seed), *common])
        werte = {**parse_matchups(mu), **parse_validate(va)}
        ergebnis["seeds"][str(seed)] = werte
        print(f"Seed {seed}: Matchup-r {werte['matchup_r']:+.2f} | MAE {werte['mae']:.1f} | "
              f"Feld-r {werte['feld_r']:+.2f} | Spearman {werte['spearman']:+.2f}", flush=True)
    if not a.ohne_crossval:
        cv = run(["scripts/crossval.py", "--games", str(games), "--legends", "24", "--seed", "1", "2", *common])
        ergebnis["crossval"] = parse_crossval(cv)
        for seed, modelle in ergebnis["crossval"].items():
            print(f"Crossval Seed {seed}: " + " | ".join(f"{k} {v:+.1%}" for k, v in modelle.items()))
    subprocess.run(["git", "checkout", "-q", "results/"], cwd=ROOT)

    if not a.schnell:
        ziel.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"Geschrieben: {ziel.relative_to(ROOT)} (mit dem PR committen)")
    if basis and not berichte(basis, ergebnis):
        sys.exit(1)

if __name__ == "__main__":
    main()
