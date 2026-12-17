"""Rückwärtstest Stufe 2: Wie gut versteht der Parser ein Set, das er noch nie gesehen hat?

Das neueste Set wird herausgenommen: Die Parser-Muster (riftbound/effects.py) werden auf einen
früheren Commit zurückgesetzt, vor dessen erster Bearbeitung für dieses Set. Gemessen wird die
Abdeckung je Karte des herausgenommenen Sets gegen die bekannten Sets, die häufigsten nicht
erkannten Effekttypen, und es wird eine feste Stichprobe von 20 Karten für die Prüfung durch
den Subagenten regel-pruefer gezogen. Die Engine wird nicht verändert; der alte Parser wird nur
für diesen Bericht aus Git geladen.

    python scripts/rueckwaertstest.py --set rad --ref d55893b
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import riftbound  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402

SKIP_TYPES = ("Rune", "Battlefield", "Legend")

# Effekttypen für nicht erkannte Sätze: erstes passendes Stichwort gewinnt
EFFEKTTYPEN = [
    ("Show Off (neue Mechanik)", r"\[show off\]"),
    ("Karte aus anderer Zone spielen", r"\bplay(?:s)? (?:that|it|that unit|four)\b|ignoring its cost"),
    ("Zielwahl (Satzteil)", r"^(?:choose|they guess)\b"),
    ("Kosten/Rabatt", r"\bcosts? \d+ (?:less|more)|additional cost|reduce (?:its|the) .*cost"),
    ("Token erzeugen", r"\btoken\b|\bcreate\b"),
    ("Schaden", r"\bdeal\b.*\bdamage|\bdamage\b|\bdeal \d+\b|\bburn\b"),
    ("Töten/Zerstören", r"\bkill\b|\bdestroy\b"),
    ("Karten ziehen/aufdecken", r"\bdraw\b|\breveal\b|\blook at\b"),
    ("Bewegen/Zurückholen", r"\bmove\b|\brecall\b|\breturn\b|\bbanish\b"),
    ("Might ändern/Buff", r"[+-]\d+ might|\bbuff\b|\bmight\b"),
    ("Keyword vergeben", r"\b(?:disarm|action|reaction|equip|assault|shield|tank|ganking|deflect|accelerate|hidden|legion|deathknell|vision|temporary|empower\w*|level|xp)\b"),
    ("Bereit/Erschöpfen/Betäuben", r"\bready\b|\bexhaust\b|\bstun\b"),
    ("Runen/Ressourcen", r"\brune\b|\bchannel\b|\benergy\b|\bpower\b|\bgold\b"),
    ("Punkte/Schlachtfeld", r"\bpoint\b|\bscore\b|\bconquer\b|\bhold\b|\bbattlefield\b"),
    ("Ablage/Recyceln", r"\btrash\b|\brecycle\b|\bdiscard\b"),
]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def lade_parser(ref: str):
    """riftbound/effects.py im Stand `ref` als eigenes Modul laden (relative Importe gehen auf das heutige Paket)."""
    src = git("show", f"{ref}:riftbound/effects.py")
    spec = importlib.util.spec_from_loader("riftbound._effects_ref", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "riftbound"
    sys.modules[spec.name] = mod
    exec(compile(src, f"{ref}:riftbound/effects.py", "exec"), mod.__dict__)
    return mod


def effekttyp(satz: str) -> str:
    s = satz.lower()
    for name, rx in EFFEKTTYPEN:
        if re.search(rx, s):
            return name
    return "Sonstiges"


def abdeckung(script_for, cards):
    und = tot = 0
    for c in cards:
        sc = script_for(c)
        und += sc.understood
        tot += sc.sentences
    return und, tot


def skript_text(sc) -> dict:
    return {"auslöser": {k: [list(e) for e in v] for k, v in sc.triggers.items()},
            "statisch": {k: v for k, v in sc.static.items()},
            "fähigkeiten": [{k: v for k, v in a.items() if k != "effects"} | {"effects": [list(e) for e in a.get("effects", [])]}
                            for a in getattr(sc, "abilities", [])],
            "nicht_verstanden": list(sc.unparsed)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", default="rad", help="herausgenommenes (neuestes) Set")
    ap.add_argument("--ref", default="d55893b", help="Parser-Stand vor der ersten Bearbeitung für dieses Set")
    ap.add_argument("--stichprobe", type=int, default=20)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="results/rueckwaertstest_stufe2.json")
    a = ap.parse_args(argv)

    alt = lade_parser(a.ref)
    from riftbound.effects import script_for as heute
    cards = [c for c in load_cards().values() if not any(t in c.card_type for t in SKIP_TYPES)]
    by_set = defaultdict(list)
    for c in cards:
        by_set[c.set_id].append(c)
    neu = by_set[a.set]
    bekannt = [c for s, cs in by_set.items() if s != a.set for c in cs]

    def zeile(sf):
        u1, t1 = abdeckung(sf, neu)
        u2, t2 = abdeckung(sf, bekannt)
        return {"unbekanntes_set": round(u1 / t1, 4), "saetze_unbekannt": [u1, t1],
                "bekannte_sets": round(u2 / t2, 4), "saetze_bekannt": [u2, t2]}

    typen, beispiele = Counter(), defaultdict(list)
    for c in neu:
        for s in alt.script_for(c).unparsed:
            t = effekttyp(s)
            typen[t] += 1
            if len(beispiele[t]) < 3:
                beispiele[t].append(f"{c.name}: {s}")

    rng = random.Random(a.seed)
    mit_text = sorted((c for c in neu if (c.text or "").strip()), key=lambda c: c.name)
    probe = rng.sample(mit_text, min(a.stichprobe, len(mit_text)))
    ergebnis = {
        "set": a.set, "parser_ref": git("rev-parse", "--short", a.ref), "code_head": git("rev-parse", "--short", "HEAD"),
        "abdeckung_je_karte": {"parser_ref": zeile(alt.script_for), "parser_heute": zeile(heute)},
        "nicht_erkannte_effekttypen": [{"typ": t, "saetze": n, "beispiele": beispiele[t]} for t, n in typen.most_common()],
        "stichprobe_seed": a.seed,
        "stichprobe": [{"name": c.name, "typ": c.card_type, "text": c.text, "skript_ref": skript_text(alt.script_for(c)),
                        "skript_heute": skript_text(heute(c))}
                       for c in probe],
    }
    Path(ROOT / a.out).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    r, h = ergebnis["abdeckung_je_karte"]["parser_ref"], ergebnis["abdeckung_je_karte"]["parser_heute"]
    print(f"Parser {ergebnis['parser_ref']}: {a.set} {r['unbekanntes_set']:.1%} gegen bekannte Sets {r['bekannte_sets']:.1%}")
    print(f"Parser heute ({ergebnis['code_head']}): {a.set} {h['unbekanntes_set']:.1%} gegen bekannte Sets {h['bekannte_sets']:.1%}")
    for t, n in typen.most_common(8):
        print(f"  {n:3d}  {t}")
    print(f"-> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
