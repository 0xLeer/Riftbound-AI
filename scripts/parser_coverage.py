"""Abdeckungsbericht des Text-Parsers (Stufe 2, Issue #10).

Nebenwert seit #50: Hauptkennzahl der Stufe 2 ist das Gold-Set (scripts/gold_set.py).
Gezählt wird ehrlich: Ein Satz gilt nur als verstanden, wenn ein Muster ihn ganz erfasst
(kein Teiltreffer, keine weggelassene Bedingung, kein reiner Platzhalter, keine verworfene
Wirkung), Keyword-Zeilen zählen mit, und die Engine die erzeugten Effektarten, statischen
Schlüssel und Keywords auch kennt. Die alte, nachsichtige Zählung steht nur zum Vergleich daneben.

Zeigt, wie viel Prozent der Kartentexte `riftbound/effects.py` versteht:
  * in den echten Turnierlisten (data/meta_decks.json), gewichtet nach Kopien,
  * je Set (jede Karte einmal),
und listet die häufigsten nicht verstandenen Sätze und Textmuster auf
(Zahlen durch N ersetzt), sortiert nach Kopien in den Turnierlisten.

Aufruf:
  python scripts/parser_coverage.py                 # Bericht -> results/parser_coverage.md
  python scripts/parser_coverage.py --min 0.90      # Exit-Code 1, wenn Turnierlisten < 90 % (für CI)
  python scripts/parser_coverage.py --set rad       # nur ein Set, mit allen offenen Sätzen
  python scripts/parser_coverage.py --check         # CI (#13): Untergrenze aus MIN_COVERAGE, fehlende Karten = Fehler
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
from riftbound.engine import Game  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402

# Untergrenze für die CI (Issue #13). Wird nach jeder Parser-Runde auf den erreichten Wert
# angehoben (Ratsche), Ziel der Stufe 2 ist 0.90. So kann keine Änderung die Abdeckung senken.
# Untergrenzen der ehrlichen Zählung (#50): Turnierlisten gewichtet und je Karte.
MIN_COVERAGE = 0.908          # alte Zählung, nur noch zum Vergleich ausgegeben
MIN_STRENG = 0.663
MIN_STRENG_ALL = 0.444
TARGET_COVERAGE = 0.90

# Kartentypen ohne Effekttext, den der Parser übersetzen muss
SKIP_TYPES = ("Rune", "Battlefield", "Legend")


def playable(card) -> bool:
    return not any(t in card.card_type for t in SKIP_TYPES)


def shape(sentence: str) -> str:
    """Textmuster: Zahlen -> N, Power-Kosten -> R, damit gleiche Formulierungen zusammenfallen."""
    s = re.sub(r"\b\d+\b", "N", sentence)
    return re.sub(r"\s+", " ", s).strip(" .").lower()


def _engine_quelltext() -> str:
    return "\n".join((ROOT / "riftbound" / f).read_text(encoding="utf-8")
                     for f in ("engine.py", "legends.py", "bots.py"))


_ENGINE = _engine_quelltext()
HANDLER = {n[4:] for n in dir(Game) if n.startswith("_fx_")}


def engine_kennt_schluessel(key: str) -> bool:
    return f'"{key}"' in _ENGINE


def engine_kennt_keyword(kw: str) -> bool:
    return f'"{kw}"' in _ENGINE or f'"{kw.lower()}"' in _ENGINE


def satz_ok(z: dict) -> bool:
    """Ehrliche Wertung eines Satzes aus Script.saetze."""
    if not z["streng"]:
        return False
    if "keyword" in z:
        return engine_kennt_keyword(z["keyword"])
    arten = [a for a in z["arten"] if a != "__add_resource__"]
    if "__add_resource__" in z["arten"] and not engine_kennt_schluessel("add_power"):
        return False
    return all(a in HANDLER for a in arten) and all(engine_kennt_schluessel(k) for k in z["statisch"])


def ehrlich(card) -> tuple[int, int]:
    saetze = script_for(card).saetze
    return sum(satz_ok(z) for z in saetze), len(saetze)


def tally(cards_with_weight, streng: bool = False) -> tuple[int, int]:
    tot = und = 0
    for c, w in cards_with_weight:
        if streng:
            u, t = ehrlich(c)
        else:
            sc = script_for(c)
            u, t = sc.understood, sc.sentences
        tot += t * w
        und += u * w
    return und, tot


def pct(und: int, tot: int) -> float:
    return und / tot if tot else 1.0


_STRENG = (0.0, 0.0)


def build(cards, decks, only_set: str | None = None, top: int = 40) -> tuple[list[str], float]:
    copies: Counter = Counter()
    for d in decks:
        for c in d.main + [d.champion]:
            copies[c] += 1

    t_und, t_tot = tally(copies.items())
    u_und, u_tot = tally((c, 1) for c in copies)
    meta_cov = pct(t_und, t_tot)
    s_und, s_tot = tally(copies.items(), streng=True)
    su_und, su_tot = tally(((c, 1) for c in copies), streng=True)

    L = ["# Abdeckung des Text-Parsers (Nebenwert)", "",
         "Hauptkennzahl der Stufe 2 ist das Gold-Set (`scripts/gold_set.py`, `results/gold_*.json`). ",
         "Diese Abdeckung zählt seit #50 ehrlich: Teiltreffer, weggelassene Bedingungen, Platzhalter, verworfene ",
         "Wirkungen und Effekte, die die Engine nicht kennt, zählen nicht; Keyword-Zeilen zählen mit. ",
         "Ob die Engine einen Schlüssel kennt, wird nur im Quelltext gesucht; das ist eine Obergrenze. ",
         "Erzeugt von `scripts/parser_coverage.py`.", "",
         "## Turnierlisten", "",
         f"- {len(decks)} Listen, {len(copies)} verschiedene Karten",
         f"- **ehrlich, gewichtet nach Kopien: {pct(s_und, s_tot):.1%}** ({s_und} von {s_tot} Sätzen)",
         f"- ehrlich, jede Karte einmal: {pct(su_und, su_tot):.1%} ({su_und} von {su_tot} Sätzen)",
         f"- alte Zählung zum Vergleich: gewichtet {meta_cov:.1%}, jede Karte einmal {pct(u_und, u_tot):.1%}", ""]

    by_set = defaultdict(list)
    for c in cards.values():
        if playable(c):
            by_set[c.set_id].append(c)
    L += ["## Je Set (jede Karte einmal, ohne Runen, Schlachtfelder, Legenden)", "",
          "| Set | Karten | Sätze (ehrlich) | verstanden | Abdeckung ehrlich | alte Zählung |", "|---|---|---|---|---|---|"]
    for sid, cs in sorted(by_set.items(), key=lambda x: -len(x[1])):
        und, tot = tally(((c, 1) for c in cs), streng=True)
        a_und, a_tot = tally((c, 1) for c in cs)
        L.append(f"| {sid} | {len(cs)} | {tot} | {und} | {pct(und, tot):.1%} | {pct(a_und, a_tot):.1%} |")
    alle = [c for cs in by_set.values() for c in cs]
    und, tot = tally(((c, 1) for c in alle), streng=True)
    a_und, a_tot = tally((c, 1) for c in alle)
    L.append(f"| **alle** | {len(alle)} | {tot} | {und} | **{pct(und, tot):.1%}** | {pct(a_und, a_tot):.1%} |")
    global _STRENG
    _STRENG = (pct(s_und, s_tot), pct(und, tot))
    L += ["", "Für ein neues Set ohne Turnierlisten zählt diese Abdeckung je Karte, nicht die gewichtete.", ""]

    # Nicht verstandene Sätze, gewichtet nach Kopien in den Turnierlisten
    sent: Counter = Counter()
    pattern: Counter = Counter()
    where: dict[str, set] = defaultdict(set)
    pool = copies if only_set is None else Counter({c: copies.get(c, 0) or 1 for c in by_set.get(only_set, [])})
    for c, w in pool.items():
        for s in [z["satz"] for z in script_for(c).saetze if not satz_ok(z)]:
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
    ap.add_argument("--check", action="store_true",
                    help=f"CI: Fehler bei Abdeckung < MIN_COVERAGE ({MIN_COVERAGE:.0%}) oder fehlenden Karten")
    ap.add_argument("--set", dest="only_set", default=None)
    ap.add_argument("--top", type=int, default=40)
    ap.add_argument("--out", default=str(ROOT / "results" / "parser_coverage.md"))
    args = ap.parse_args(argv)

    cards = load_cards()
    decks, missing = load_meta_decks(cards)
    if args.check:
        args.out = args.out if args.out != str(ROOT / "results" / "parser_coverage.md") else None
    lines, meta_cov = build(cards, decks, args.only_set, args.top)
    if args.only_set is None and args.out:
        Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    streng_meta, streng_alle = _STRENG
    print(f"Parser-Abdeckung ehrlich: Turnierlisten {streng_meta:.1%}, je Karte {streng_alle:.1%} "
          f"(alte Zählung Turnierlisten {meta_cov:.1%})")
    rc = 0
    if missing:
        print("Fehlende Kartennamen:", ", ".join(sorted(missing)))
        if args.check:
            print("FEHLER: Turnierlisten enthalten Karten, die in den Kartendaten fehlen. "
                  "Abhilfe: python scripts/fetch_data.py oder Eintrag in data/extra-cards.json")
            rc = 1
    minimum = args.min if args.min is not None else (MIN_STRENG if args.check else None)
    if minimum is not None and streng_meta < minimum:
        print(f"FEHLER: ehrliche Abdeckung {streng_meta:.1%} liegt unter der Untergrenze {minimum:.1%}")
        rc = 1
    if args.check and streng_alle < MIN_STRENG_ALL:
        print(f"FEHLER: ehrliche Abdeckung je Karte {streng_alle:.1%} liegt unter {MIN_STRENG_ALL:.1%}")
        rc = 1
    if args.check and rc == 0:
        print(f"OK: 0 fehlende Karten, ehrliche Abdeckung {streng_meta:.1%} >= {minimum:.1%}, "
              f"je Karte {streng_alle:.1%} >= {MIN_STRENG_ALL:.1%}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
