"""Woran hängt die simulierte Siegquote? Fehleranalyse der Simulation gegen echte Daten.

Liest results/matchup_validation.md (zuerst scripts/matchups.py laufen lassen) und
korreliert je Legende einfache Deck-Merkmale (Durchschnitt über alle Turnierlisten) mit
  * der simulierten Siegquote gegen das Feld,
  * der echten Siegquote gegen das Feld,
  * dem Fehler (Simulation − echt).
Ein Merkmal, das stark mit der Simulation, aber kaum mit den echten Daten zusammenhängt,
zeigt, was die Simulation über- oder unterbewertet.

Aufruf:  python scripts/sim_bias.py
"""
from __future__ import annotations

import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.cards import load_cards  # noqa: E402
from riftbound.effects import script_for  # noqa: E402
from riftbound.engine import is_gear, is_spell, is_unit_card  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402
from scripts.matchups import matrix_key, pearson  # noqa: E402

FEATURES = {
    "Einheiten": lambda d: sum(1 for c in d.main if is_unit_card(c)),
    "Might der Einheiten": lambda d: sum(c.might or 0 for c in d.main if is_unit_card(c)),
    "Ausrüstung": lambda d: sum(1 for c in d.main if is_gear(c)),
    "Zauber": lambda d: sum(1 for c in d.main if is_spell(c)),
    "Reaktionen": lambda d: sum(1 for c in d.main if script_for(c).speed == "reaction"),
    "Parser-Abdeckung": lambda d: d.coverage,
}


def read_field(path: Path) -> dict[str, tuple[float, float]]:
    txt = path.read_text(encoding="utf-8").split("## Größte")[0]
    return {name.upper(): (int(s) / 100, int(r) / 100)
            for name, s, r in re.findall(r"\| (.+?) \| (\d+)% \| (\d+)% \|", txt)}


def main() -> None:
    field = read_field(ROOT / "results" / "matchup_validation.md")
    decks, _ = load_meta_decks(load_cards())
    by = defaultdict(list)
    for d in decks:
        by[matrix_key(d.legend.name)].append(d)
    names = [k for k in field if k in by]
    sim = [field[k][0] for k in names]
    real = [field[k][1] for k in names]
    err = [s - r for s, r in zip(sim, real)]
    print(f"{len(names)} Legenden aus results/matchup_validation.md\n")
    print(f"{'Merkmal':22} {'vs. Sim':>8} {'vs. echt':>9} {'vs. Fehler':>11}")
    for label, f in FEATURES.items():
        v = [statistics.mean(f(d) for d in by[k]) for k in names]
        print(f"{label:22} {pearson(v, sim):+8.2f} {pearson(v, real):+9.2f} {pearson(v, err):+11.2f}")
    print("\nGrößte Fehler je Legende (Simulation − echt):")
    for k, e in sorted(zip(names, err), key=lambda x: -abs(x[1]))[:10]:
        print(f"  {k.title():14} {e:+.0%}")


if __name__ == "__main__":
    main()
