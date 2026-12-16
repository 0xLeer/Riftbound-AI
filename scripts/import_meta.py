"""data/meta_top3.json (aus scripts/browser/2_turnierlisten.js) ins Projekt übernehmen.

Schreibt data/meta_decks.json (Decklisten) und data/meta_rows.json (Platzierungen)
und meldet Kartennamen, die in den Kartendaten fehlen (dann Schritt 1 wiederholen
oder die Karte in data/extra-cards.json nachtragen).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.cards import load_cards  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402


def main():
    src = json.loads((ROOT / "data" / "meta_top3.json").read_text(encoding="utf-8"))
    (ROOT / "data" / "meta_decks.json").write_text(json.dumps(
        {"source": src.get("source"), "since": src.get("since"), "meta": src.get("meta"), "decks": src["decks"]},
        ensure_ascii=False), encoding="utf-8")
    (ROOT / "data" / "meta_rows.json").write_text(json.dumps(
        {"events": src["events"], "rows": src["rows"]}, ensure_ascii=False), encoding="utf-8")
    decks, missing = load_meta_decks(load_cards())
    print(f"{len(src['decks'])} Listen, {len(src['rows'])} Platzierungen aus {len(src['events'])} Turnieren übernommen")
    print(f"{len(decks)} Listen ladbar")
    if missing:
        print("Fehlende Kartennamen:", ", ".join(sorted(missing)))


if __name__ == "__main__":
    main()
