"""Abdeckungsbericht des Text-Parsers (Stufe 2, Issue #10).

Zeigt, wie viel Prozent der Kartentexte `riftbound/effects.py` versteht:
  * in den echten Turnierlisten (data/meta_decks.json), gewichtet nach Kopien,
  * je Set (jede Karte einmal),
und listet die häufigsten nicht verstandenen Sätze und Textmuster auf
(Zahlen durch N ersetzt), sortiert nach Kopien in den Turnierlisten.

Aufruf:
  python scripts/parser_coverage.py                 # Bericht -> results/parser_coverage.md
  python scripts/parser_coverage.py --min 0.90      # Exit-Code 1, wenn Turnierlisten < 90 % (für CI)
  python scripts/parser_coverage.py --set rad       # nur ein Set, mit allen offenen Sätzen
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.cards import load_cards  # noqa: E402
from riftbound.effects import script_for  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402

# Kartentypen ohne Effekttext, den der Parser übersetzen muss
SKIP_TYPES = ("Rune", "Battlefield", "Legend")


def playable(card) -> bool:
    return not any(t in card.card_type for t in SKIP_TYPES)


def shape(sentence: str) -> str:
    """Textmuster: Zahlen -> N, Power-Kosten -> R, damit gleiche Formulierungen zusammenfallen."""
    s = re.sub(r"\b\d+\b", "N", sentence)
    return re.sub(r"\s+", " ", s).strip(" .").lower()


def tally(cards_with_weight) -> tuple[int, int]:
    tot = und = 0
    for c, w in cards_with_weight:
        sc = script_for(c)
        tot += sc.sentences * w
        und += sc.understood * w
    return und, tot


def pct(und: int, tot: int) -> float:
    return und / tot if tot else 1.0


def build(cards, decks, only_set: str | None = None, top: int = 40) -> tuple[list[str], float]:
    copies: Counter = Counter()
    for d in decks:
        for c in d.main + [d.champion]:
            copies[c] += 1

    t_und, t_tot = tally(copies.items())
    u_und, u_tot = tally((c, 1) for c in copies)
    meta_cov = pct(t_und, t_tot)

    L = ["# Abdeckung des Text-Parsers", "",
         "Anteil der Kartensätze, denen `riftbound/effects.py` einen Effekt oder Auslöser zuordnet. ",
         "Erzeugt von `scripts/parser_coverage.py`. Ziel Stufe 2: Turnierlisten **≥ 90 %**.", "",
         "## Turnierlisten", "",
         f"- {len(decks)} Listen, {len(copies)} verschiedene Karten",
         f"- **gewichtet nach Kopien: {meta_cov:.1%}** ({t_und} von {t_tot} Sätzen)",
         f"- jede Karte einmal: {pct(u_und, u_tot):.1%} ({u_und} von {u_tot} Sätzen)", ""]

    by_set = defaultdict(list)
    for c in cards.values():
        if playable(c):
            by_set[c.set_id].append(c)
    L += ["## Je Set (jede Karte einmal, ohne Runen, Schlachtfelder, Legenden)", "",
          "| Set | Karten | Sätze | verstanden | Abdeckung |", "|---|---|---|---|---|"]
    for sid, cs in sorted(by_set.items(), key=lambda x: -len(x[1])):
        und, tot = tally((c, 1) for c in cs)
        L.append(f"| {sid} | {len(cs)} | {tot} | {und} | {pct(und, tot):.1%} |")
    L.append("")

    # Nicht verstandene Sätze, gewichtet nach Kopien in den Turnierlisten
    sent: Counter = Counter()
    pattern: Counter = Counter()
    where: dict[str, set] = defaultdict(set)
    pool = copies if only_set is None else Counter({c: copies.get(c, 0) or 1 for c in by_set.get(only_set, [])})
    for c, w in pool.items():
        for s in script_for(c).unparsed:
            sent[s] += w
            pattern[shape(s)] += w
            where[s].add(c.name)
    title = "Turnierlisten" if only_set is None else f"Set {only_set}"
    L += [f"## Häufigste nicht verstandene Textmuster ({title}, gewichtet nach Kopien)", "",
          "| Kopien | Muster |", "|---|---|"]
    L += [f"| {n} | {p} |" for p, n in pattern.most_common(top)]
    L += ["", f"## Häufigste nicht verstandene Sätze ({title})", "", "| Kopien | Satz | Karten |", "|---|---|---|"]
    for s, n in sent.most_common(top if only_set is None else len(sent)):
        names = ", ".join(sorted(where[s]))
        L.append(f"| {n} | {s} | {names} |")
    return L, meta_cov


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min", type=float, default=None, help="Mindestabdeckung der Turnierlisten (0-1)")
    ap.add_argument("--set", dest="only_set", default=None)
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--out", default=str(ROOT / "results" / "parser_coverage.md"))
    args = ap.parse_args(argv)

    cards = load_cards()
    decks, missing = load_meta_decks(cards)
    lines, meta_cov = build(cards, decks, args.only_set, args.top)
    if args.only_set is None:
        Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    print(f"Parser-Abdeckung Turnierlisten: {meta_cov:.1%}")
    if missing:
        print("Fehlende Kartennamen:", ", ".join(sorted(missing)))
    if args.min is not None and meta_cov < args.min:
        print(f"FEHLER: Abdeckung {meta_cov:.1%} liegt unter dem Zielwert {args.min:.0%}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
