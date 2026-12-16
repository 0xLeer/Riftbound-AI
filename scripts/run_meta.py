"""Metadecks aus echten Turnieren gegeneinander simulieren.

Aufruf:  python scripts/run_meta.py --games 60
Liest data/meta_decks.json und data/meta_field.json, schreibt results/meta_report.md
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.bots import GreedyBot  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402
from riftbound.effects import coverage  # noqa: E402
from riftbound.sim import round_robin  # noqa: E402


def field_table(path: Path) -> list[str]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    lines = []
    for ev in data["events"]:
        st = ev["standings"]
        n = len(st)
        cnt = Counter(s["legend"] for s in st)
        top8 = Counter(s["legend"] for s in st if s["rank"] <= 8)
        top32 = Counter(s["legend"] for s in st if s["rank"] <= 32)
        lines += [f"### {ev['name']} ({ev['date']}, {ev['players']} Spieler, {n} Decks erfasst)", "",
                  "| Legende | Decks | Anteil | Top 32 | Top 8 | Ø Platz |", "|---|---|---|---|---|---|"]
        ranks = defaultdict(list)
        for s in st:
            ranks[s["legend"]].append(s["rank"])
        for leg, k in cnt.most_common(15):
            lines.append(f"| {leg} | {k} | {k / n:.1%} | {top32.get(leg, 0)} | {top8.get(leg, 0)} | "
                         f"{statistics.mean(ranks[leg]):.0f} |")
        lines.append("")
    lines += overall_table(ROOT / "data" / "meta_rows.json")
    return lines


def overall_table(path: Path) -> list[str]:
    """Alle grossen Radiance-Turniere seit dem Bann (23.11.2026) zusammen."""
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [r for r in data["rows"] if ", " in (r.get("legend") or "")]
    n = len(rows)
    by = defaultdict(list)
    for r in rows:
        by[r["legend"]].append(r)
    L = [f"### Alle grossen Turniere seit dem Bann ({len(data['events'])} Events mit 64+ Spielern, "
         f"{n} Platzierungen mit bekannter Legende)", "",
         "Perzentil = Platz geteilt durch Teilnehmerzahl (kleiner ist besser, 50 % wäre Durchschnitt).", "",
         "| Legende | Decks | Anteil | Top 8 | Ø Perzentil |", "|---|---|---|---|---|"]
    stats = []
    for leg, rs in by.items():
        pct = statistics.mean(r["rank"] / r["players"] for r in rs)
        stats.append((leg, len(rs), sum(r["rank"] <= 8 for r in rs), pct))
    for leg, k, t8, pct in sorted(stats, key=lambda x: -x[1])[:30]:
        L.append(f"| {leg} | {k} | {k / n:.1%} | {t8} | {pct:.0%} |")
    return L + [""]


def canon(name: str) -> str:
    """'Kai'sa, Daughter of the Void' == 'Kai'Sa - Daughter of the Void'."""
    return re.sub(r"[^a-z]", "", name.lower().replace(",", " -"))


def d_cov(d) -> float:
    return coverage(d.main + [d.champion])


def real_percentiles(path: Path) -> dict:
    if not path.exists():
        return {}
    rows = [r for r in json.loads(path.read_text(encoding="utf-8"))["rows"] if ", " in (r.get("legend") or "")]
    by = defaultdict(list)
    for r in rows:
        by[canon(r["legend"])].append(r["rank"] / r["players"])
    return {k: (statistics.mean(v), len(v)) for k, v in by.items()}


def spearman(a: list, b: list) -> float:
    def ranks(x):
        order = sorted(range(len(x)), key=lambda i: x[i])
        r = [0.0] * len(x)
        for pos, i in enumerate(order):
            r[i] = pos
        return r
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** 0.5
    vb = sum((y - mb) ** 2 for y in rb) ** 0.5
    return cov / (va * vb) if va and vb else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=60)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    cards = load_cards()
    decks, missing = load_meta_decks(cards)
    bad = [(d, d.validate(strict_domains=False)) for d in decks]
    ok = [d for d, p in bad if not p or (len(p) == 1 and "Hauptdeck" in p[0] and len(d.main) >= 37)]
    print(f"{len(decks)} Turnierdecks geladen, {len(ok)} vollständig, {len(missing)} unbekannte Kartennamen")
    for d, p in bad:
        if p:
            print("  !", d.name, p[:2])

    t = time.time()
    matrix, results = round_robin(ok, GreedyBot, games=args.games, seed=args.seed)
    total = sum(r.games for r in results)
    avg = sorted(((statistics.mean(row[:i] + row[i + 1:]), d) for i, (row, d) in enumerate(zip(matrix, ok))),
                 key=lambda x: -x[0])

    # Siegquote pro Legende (über alle Listen dieser Legende)
    by_legend = defaultdict(list)
    for wr, d in avg:
        by_legend[d.legend.name].append(wr)

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    L = ["# Riftbound AI – Meta-Report", "",
         "## 1. Echte Turnierdaten (aktuellste Regionals)", ""]
    L += field_table(ROOT / "data" / "meta_field.json")
    real = real_percentiles(ROOT / "data" / "meta_rows.json")
    sim_leg = {canon(leg): statistics.mean(w) for leg, w in by_legend.items()}
    common = [k for k in sim_leg if k in real and real[k][1] >= 30]
    rho = spearman([sim_leg[k] for k in common], [-real[k][0] for k in common]) if len(common) > 3 else float("nan")
    L += ["## 2. Simulation der Turnierdecks (Engine v0.2 mit Effekt-System)", "",
          f"{len(ok)} Decklisten, {total} Partien in {time.time() - t:.0f} s, {args.games} pro Paarung, "
          "GreedyBot gegen GreedyBot.", "",
          f"Die Engine versteht im Schnitt **{statistics.mean(d_cov(d) for d in ok):.0%}** der Kartentexte "
          "dieser Listen (Anteil erkannter Sätze). Fähigkeiten sind für 26 der meistgespielten Legenden umgesetzt.", "",
          "### Wie gut passt die Simulation zur Realität?", "",
          f"Rangkorrelation (Spearman) zwischen simulierter Siegquote und echter Durchschnittsplatzierung "
          f"für {len(common)} Legenden mit mindestens 30 echten Turnierdecks: **{rho:+.2f}** "
          "(+1 = gleiche Reihenfolge, 0 = kein Zusammenhang, -1 = umgekehrt). "
          "Zum Vergleich: Engine v0.1 ohne Effekte kam auf +0.09.", "",
          "| Legende | Simulierte Siegquote | Echtes Ø Perzentil | Echte Decks |", "|---|---|---|---|"]
    for k in sorted(common, key=lambda k: -sim_leg[k]):
        L.append(f"| {k} | {sim_leg[k]:.0%} | {real[k][0]:.0%} | {real[k][1]} |")
    L += ["", "### Alle Listen", "",
          "| Rang | Legende | Spieler | Turnier | Platz | Text verstanden | Ø Siegquote |",
          "|---|---|---|---|---|---|---|"]
    for rank, (wr, d) in enumerate(avg, 1):
        i = d.info
        L.append(f"| {rank} | {d.legend.name} | {i.get('player') or ''} | {i.get('event_short') or ''} | "
                 f"{i.get('place') or ''} | {d_cov(d):.0%} | {wr:.0%} |")
    L += ["", "### Pro Legende", "", "| Legende | Listen | Ø Siegquote |", "|---|---|---|"]
    for leg, wrs in sorted(by_legend.items(), key=lambda x: -statistics.mean(x[1])):
        L.append(f"| {leg} | {len(wrs)} | {statistics.mean(wrs):.0%} |")
    if missing:
        L += ["", "### Nicht gefundene Kartennamen", "", ", ".join(sorted(missing))]
    (out / "meta_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
