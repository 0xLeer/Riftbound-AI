"""Konsens-Deckliste einer Legende aus den bestplatzierten Turnierlisten.

Gewicht einer Liste = 1 - Platz/Teilnehmer (besser platziert = mehr Gewicht).
Pro Karte wird die gewichtete durchschnittliche Kopienzahl berechnet; die
Liste wird mit den Karten mit den höchsten Durchschnitten auf 40 aufgefüllt.
Aufruf:  python scripts/consensus_list.py Sett
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def consensus(champ: str):
    recs = [r for r in json.loads((ROOT / "data" / "meta_decks.json").read_text(encoding="utf-8"))["decks"]
            if r["sections"].get("legend") and r["sections"]["legend"][0][1].lower().startswith(champ.lower())]
    weights = []
    for r in recs:
        place, players = r.get("place") or 0, r.get("players") or 0
        weights.append(max(0.05, 1 - place / players) if place and players else 0.5)
    W = sum(weights)

    def avg(section):
        acc = defaultdict(float)
        for r, w in zip(recs, weights):
            for n, name in r["sections"].get(section, []):
                acc[name] += n * w
        return {k: v / W for k, v in acc.items()}

    champs = Counter()
    for r, w in zip(recs, weights):
        champs[r["sections"]["champion"][0][1]] += w
    champion = champs.most_common(1)[0][0]
    main = defaultdict(float)
    for sec in ("unit", "gear", "spell"):
        for k, v in avg(sec).items():
            main[k] += v
    main[champion] = max(0.0, main.get(champion, 0) - 1)   # Champion steckt separat in der Liste
    # Auf 39 Karten (+ Champion) runden
    counts = {k: min(3, int(v)) for k, v in main.items()}
    rest = sorted(main.items(), key=lambda kv: -(kv[1] - int(kv[1])))
    total = sum(counts.values())
    for k, v in rest:
        if total >= 39:
            break
        if counts[k] < 3 and v - int(v) > 0.2:
            counts[k] += 1
            total += 1
    while total > 39:
        k = min((k for k in counts if counts[k] > 0), key=lambda k: main[k] / counts[k])
        counts[k] -= 1
        total -= 1
    counts = {k: v for k, v in counts.items() if v > 0}
    bfs = Counter()
    for r, w in zip(recs, weights):
        for _, name in r["sections"].get("battlefields", []):
            bfs[name] += w
    runes = avg("runes")
    side = {k: round(v) for k, v in sorted(avg("sideboard").items(), key=lambda kv: -kv[1]) if round(v) > 0}
    return {"lists": len(recs), "champion": champion, "main": counts, "battlefields": [b for b, _ in bfs.most_common(3)],
            "runes": {k: round(v) for k, v in runes.items()}, "sideboard": side,
            "support": {k: round(main[k] + (1 if k == champion else 0), 2) for k in counts}}


if __name__ == "__main__":
    c = consensus(sys.argv[1] if len(sys.argv) > 1 else "Sett")
    print(json.dumps(c, ensure_ascii=False, indent=1))
