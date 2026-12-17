"""Auswahl des Gold-Sets (#50): je 20 Karten aus drei Sets, nach Effekttypen gestreut.

Reproduzierbar: feste Sets, fester Seed. Effekttyp = erstes passendes Stichwort aus
scripts/rueckwaertstest.py (EFFEKTTYPEN) über den ganzen Kartentext ohne Erinnerungstext.
Je Set reihum ein Typ nach dem anderen (häufigste zuerst), je Runde eine Zufallskarte,
bis 20 Karten gezogen sind. Karten ohne Effektsatz (reine Keyword-Einheiten) zählen nicht.

    python gold/auswahl.py
"""
from __future__ import annotations

import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from riftbound.cards import load_cards  # noqa: E402
from rueckwaertstest import SKIP_TYPES, effekttyp  # noqa: E402

BEKANNT = ("ogn", "ven")      # Origins (Kernset), Vendetta (vorletztes Set)
ZURUECK = "rad"               # Radiance, neuestes Set: zurückgehalten
JE_SET = 20
SEED = 50


def haupttyp(card) -> str | None:
    text = re.sub(r"\([^)]*\)", "", card.text or "")
    saetze = [s for s in re.split(r"(?<=[.!])\s+|\n", text) if len(s.strip()) > 12]
    return effekttyp(" ".join(saetze)) if saetze else None


def auswahl() -> list[tuple[str, str, str]]:
    """[(Set, Kartenname, Effekttyp)] in fester Reihenfolge."""
    karten = [c for c in load_cards().values() if not any(t in c.card_type for t in SKIP_TYPES)]
    rng = random.Random(SEED)
    out = []
    for s in (*BEKANNT, ZURUECK):
        nach_typ = defaultdict(list)
        for c in sorted((c for c in karten if c.set_id == s), key=lambda c: c.name):
            t = haupttyp(c)
            if t:
                nach_typ[t].append(c)
        typen = sorted(nach_typ, key=lambda t: (-len(nach_typ[t]), t))
        gezogen, namen = [], set()
        while len(gezogen) < JE_SET:
            for t in typen:
                frei = [c for c in nach_typ[t] if c.name.split(" (")[0] not in namen]
                if frei and len(gezogen) < JE_SET:
                    c = rng.choice(frei)
                    namen.add(c.name.split(" (")[0])
                    gezogen.append((s, c.name, t))
        out += gezogen
    return out


if __name__ == "__main__":
    for s, n, t in auswahl():
        print(f"{s} | {t} | {n}")
