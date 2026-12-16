"""Kartendaten aktualisieren.

Standard: Riftcodex-API (enthält auch neuere Sets). Muss im Netzwerk erlaubt sein.
Fallback: GitHub-Datensatz apitcg/riftbound-tcg-data (Stand Feb. 2026,
nur Origins, Proving Grounds, Spiritforged).

Aufruf:  python scripts/fetch_data.py            # Riftcodex
         python scripts/fetch_data.py --github   # GitHub-Fallback
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data"
GITHUB = "https://raw.githubusercontent.com/apitcg/riftbound-tcg-data/main"
RIFTCODEX = "https://api.riftcodex.com"


def get(url: str):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def from_github() -> None:
    sets = get(f"{GITHUB}/sets/en.json")
    (OUT / "sets.json").write_text(json.dumps(sets, indent=1), encoding="utf-8")
    for s in sets:
        cards = get(f"{GITHUB}/cards/en/{s['id']}.json")
        (OUT / "cards" / f"{s['id']}.json").write_text(json.dumps(cards, indent=1), encoding="utf-8")
        print(s["id"], len(cards))


def from_riftcodex() -> None:
    """Lädt alle Karten seitenweise und speichert sie roh in data/riftcodex/.

    Hinweis: Das Riftcodex-Format unterscheidet sich vom GitHub-Format.
    cards.py liest aktuell das GitHub-Format; ein Adapter ist der nächste Schritt.
    """
    target = OUT / "riftcodex"
    target.mkdir(parents=True, exist_ok=True)
    page, items = 1, []
    while True:
        data = get(f"{RIFTCODEX}/cards?size=100&page={page}")
        items += data["items"]
        if page >= data.get("pages", 1):
            break
        page += 1
    (target / "cards.json").write_text(json.dumps(items, indent=1), encoding="utf-8")
    print(f"{len(items)} Karten von Riftcodex geladen")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--github", action="store_true")
    args = ap.parse_args()
    from_github() if args.github else from_riftcodex()
