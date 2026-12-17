"""Effekt-Inventur aller Sets (#54): Welche Effekttypen gibt es, wie oft, und was fehlt dem Parser?

Nur Analyse, kein Parser-Code. Jeder Satz eines Kartentexts (ohne Erinnerungstext und ohne
reine Keyword-Zeilen) wird per Stichwort allen passenden Effekttypen zugeordnet (ein Satz kann
mehrere Typen haben, z. B. "Deal 3 to a unit. Draw 1." -> Schaden, Ziehen). Je Typ berichtet:

- Karten und Sätze über alle Sets, Anteil der Karten im neuesten Set,
- Kopien in den Turnierlisten (data/meta_decks.json),
- wie viele dieser Sätze der Parser laut Zählung nicht versteht (`Script.unparsed`). Achtung:
  Die Zählung überschätzt das Verständnis deutlich (#49: 1 von 20 Karten wirklich korrekt), der
  Wert ist also eine Untergrenze für die Lücke,
- wie viele Gold-Karten (#50) den Typ haben, wenn eine Gold-Liste vorliegt (`--gold`).

Zugeordnet wird nur der Effektteil eines Satzes: Auslöser ("When I move, ...") und Kosten
("exhaust: ...") werden vorher abgetrennt.

Priorität für künftige Parser-Runden: Mittelwert aus dem Anteil der Karten mit einem nicht
verstandenen Satz dieses Typs über alle Sets (neuestes Set eingeschlossen) und dem gleichen
Anteil im neuesten Set. Das neueste Set zählt damit etwas mehr als die älteren.

Aufruf:
  python scripts/effekt_inventur.py                       # -> results/effekt_inventur_<hash>.{json,md}
  python scripts/effekt_inventur.py --gold data/gold.json # mit Gold-Abdeckung
  python scripts/effekt_inventur.py --entwurf             # nur Konsole
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.cards import card_key, load_cards  # noqa: E402
from riftbound.effects import script_for  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402

RESULTS = ROOT / "results"
SKIP_TYPES = ("Rune", "Battlefield", "Legend", "Token")
# Set-Kürzel aus den Kartendaten -> Set-ID (Promo-Sets bleiben außen vor)
SET_ALIAS = {"ogn": "OGN", "origins": "OGN", "ogs": "OGS", "sfd": "SFD", "spiritforged": "SFD",
             "unl": "UNL", "ven": "VEN", "rad": "RAD"}

# Effekttypen: (Name, Muster auf den kleingeschriebenen Satz). Alle passenden zählen.
EFFEKTTYPEN = [
    ("Schaden", r"\bdeal\b|\bdamage\b|\bburn\b"),
    ("Töten/Zerstören", r"\bkill\b|\bdestroy\b"),
    ("Verbannen", r"\bbanish"),
    ("Auf die Hand zurück", r"\breturn\b[^.]*\bhand\b"),
    ("Bewegen", r"\bmove[sd]?\b|\bmoving\b"),
    ("Zurückrufen (Recall)", r"\brecall"),
    ("Karten ziehen", r"\bdraws?\b"),
    ("Aufdecken/Ansehen/Vorhersagen", r"\breveal|\blook at\b|\bpredict\b"),
    ("Might ändern/Buff", r"[+\-–]\s*\d*\s*might|\bbuff\b|might (?:is|becomes?)\b|base might"),
    ("Keyword vergeben", r"\b(?:give|gives|gain|gains|have|has)\b[^.]*\b(?:assault|shield|tank|ganking|deflect|"
                         r"accelerate|hidden|vision|temporary|disarm|backline|weaponmaster|ambush|deathknell)\b"),
    ("Betäuben/Entwaffnen", r"\bstun|\bdisarm"),
    ("Bereit machen", r"\bready\b|\breadies\b"),
    ("Erschöpfen", r"\bexhaust"),
    ("Token erzeugen", r"\btoken\b"),
    ("Karte aus anderer Zone spielen", r"\bplay\b[^.]*\bfrom (?:your|their|a|the) (?:trash|deck|main deck|hand of)|"
                                       r"\bplays? (?:that|it|it back|that unit)\b|ignoring its cost"),
    ("Kosten/Rabatt", r"\bcosts? \d+ (?:less|more)|\bcosts? less\b|additional cost|reduce[ds]? [^.]*cost|ignore this"),
    ("Runen/Energie", r"\brunes?\b|\bchannel|\benergy\b(?! cost)|\[add\]|\badd\b"),
    ("Punkte/Erobern/Halten", r"\bpoints?\b|\bscore|\bconquer|\bhold"),
    ("Ablage/Recyceln/Abwerfen", r"\btrash\b|\brecycle|\bdiscard"),
    ("Konter", r"\bcounter\b"),
    ("Zielwahl/Wahl", r"^choose\b|\bchoose (?:one|a|an|up to)\b"),
    ("Kampf/Showdown", r"\bcombat\b|\bshowdown|\battack|\bdefend"),
    ("Kopieren/Tauschen", r"\bcopy\b|\bcopies\b|\bswap|\bexchange\b|\binstead of\b[^.]*\bmight\b"),
    ("Level/XP/Empower", r"\blevel\b|\bxp\b|\bempower"),
    ("Show Off/Flow/Repeat", r"\bshow off\b|\bflow\b|\brepeat\b"),
]

KEYWORD_LINE = re.compile(r"^[A-Z][A-Z\- 0-9R]*$")


def sentences(text: str) -> list[str]:
    """Effekt-Sätze eines Kartentexts: ohne Erinnerungstext, ohne reine Keyword-Zeilen."""
    body = re.sub(r"\([^)]*\)", "", text or "")
    out = []
    for line in body.split("\n"):
        line = re.sub(r"\s+", " ", line.replace("[>]", "").replace("→", "").replace("—", "")).strip()
        if not line or KEYWORD_LINE.fullmatch(line):
            continue
        for s in re.split(r"(?<=[.!])\s+", line):
            s = s.strip(" .")
            if s and not KEYWORD_LINE.fullmatch(s):
                out.append(s)
    return out


TRIGGER_PREFIX = re.compile(
    r"^(?:when(?:ever)?|the (?:first|second|third|next) time|at the (?:start|end) of|after|if|while|"
    r"each time|until)\b[^,]*,\s*", re.I)
COST_PREFIX = re.compile(r"^[^:]{1,40}:\s*")


def effektteil(satz: str) -> str:
    """Nur der Effekt: Auslöser ("When I move, ...") und Kosten ("exhaust: ...") abtrennen,
    damit sie nicht als Effekt zählen."""
    s = COST_PREFIX.sub("", satz.strip()) if ":" in satz[:42] else satz.strip()
    for _ in range(2):  # "When you play me, if ..., draw 1"
        s = TRIGGER_PREFIX.sub("", s)
    return s


def typen(satz: str) -> list[str]:
    s = effektteil(satz).lower()
    hits = [name for name, rx in EFFEKTTYPEN if re.search(rx, s)]
    return hits or ["Sonstiges"]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def nicht_verstanden(satz: str, unparsed_norm: list[str]) -> bool:
    """Grobe Zuordnung: Der Satz gilt als nicht verstanden, wenn ein vom Parser gemeldeter
    nicht verstandener Satz in ihm steckt oder umgekehrt (der Parser schneidet Vorsätze ab)."""
    n = _norm(satz)
    return any(u and (u in n or n in u) for u in unparsed_norm)


def lade_gold(path: Path | None) -> set[str]:
    """Gold-Liste: JSON-Liste von Namen oder Objekten mit "name"/"karte", auch unter "karten"."""
    if not path:
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("karten") or data.get("cards") or []
    names = set()
    for x in data:
        n = x if isinstance(x, str) else (x.get("name") or x.get("karte") or "")
        if n:
            names.add(card_key(n))
    return names


def inventur(gold_path: Path | None = None) -> dict:
    cards = load_cards()
    decks, _ = load_meta_decks(cards)
    copies: Counter = Counter()
    for d in decks:
        for c in d.main + [d.champion]:
            copies[c.name] += 1
    gold = lade_gold(gold_path)

    pool = [c for c in cards.values()
            if not any(t in c.card_type for t in SKIP_TYPES) and c.set_id in SET_ALIAS]
    sets = sorted({SET_ALIAS[c.set_id] for c in pool})
    newest = "RAD" if "RAD" in sets else sets[-1]
    n_cards = Counter(SET_ALIAS[c.set_id] for c in pool)

    stat = defaultdict(lambda: {"karten": set(), "saetze": 0, "luecke_karten": set(), "luecke_saetze": 0,
                                "neu_karten": set(), "neu_luecke": set(), "kopien": 0, "gold": set(),
                                "beispiele": []})
    gold_found, gold_found_names = set(), set()
    for c in pool:
        sid = SET_ALIAS[c.set_id]
        unparsed = [_norm(u) for u in script_for(c).unparsed]
        is_gold = card_key(c.name) in gold
        if is_gold:
            gold_found.add(card_key(c.name))
            gold_found_names.add(f"{sid} {c.name}")
        seen = set()
        for s in sentences(c.text):
            gap = nicht_verstanden(s, unparsed)
            for t in typen(s):
                st = stat[t]
                st["saetze"] += 1
                st["karten"].add(c.name)
                if sid == newest:
                    st["neu_karten"].add(c.name)
                if gap:
                    st["luecke_saetze"] += 1
                    st["luecke_karten"].add(c.name)
                    if sid == newest:
                        st["neu_luecke"].add(c.name)
                    if len(st["beispiele"]) < 3 and sid == newest:
                        st["beispiele"].append(f"{c.name}: {s}")
                if t not in seen:
                    st["kopien"] += copies.get(c.name, 0)
                    seen.add(t)
                if is_gold:
                    st["gold"].add(c.name)

    total, total_new = len(pool), n_cards[newest]
    rows = []
    for t, st in stat.items():
        a_all = len(st["luecke_karten"]) / total
        a_new = len(st["neu_luecke"]) / total_new if total_new else 0.0
        rows.append({
            "typ": t, "karten": len(st["karten"]), "saetze": st["saetze"],
            "anteil_karten_alle": round(len(st["karten"]) / total, 4),
            "karten_neuestes_set": len(st["neu_karten"]),
            "anteil_karten_neuestes_set": round(len(st["neu_karten"]) / total_new, 4) if total_new else 0.0,
            "turnier_kopien": st["kopien"],
            "nicht_verstanden_saetze": st["luecke_saetze"],
            "nicht_verstanden_karten": len(st["luecke_karten"]),
            "nicht_verstanden_karten_neuestes_set": len(st["neu_luecke"]),
            "gold_karten": len(st["gold"]) if gold else None,
            "prioritaet": round((a_all + a_new) / 2, 4),
            "beispiele_neuestes_set": st["beispiele"],
        })
    # "Sonstiges" ist kein Effekttyp, den eine Parser-Runde gezielt angehen kann: ohne Rang ans Ende
    rows.sort(key=lambda r: (r["typ"] == "Sonstiges", -r["prioritaet"], -r["turnier_kopien"], r["typ"]))
    for i, r in enumerate(rows, 1):
        r["rang"] = None if r["typ"] == "Sonstiges" else i
    return {"neuestes_set": newest, "karten": total, "karten_je_set": dict(n_cards),
            "turnierdecks": len(decks), "gold_datei": str(gold_path) if gold_path else None,
            "gold_karten_gefunden": len(gold_found) if gold else None,
            "gold_karten_gesucht": len(gold) if gold else None,
            "gold_namen": sorted(gold_found_names), "typen": rows}


def markdown(res: dict) -> str:
    def p(x):
        return f"{100 * x:.1f} %".replace(".", ",")
    new = res["neuestes_set"]
    L = ["# Effekt-Inventur aller Sets", "",
         f"Commit `{res.get('commit', '?')[:7]}` · {res.get('datum', '')} · {res['karten']} spielbare Karten "
         f"({', '.join(f'{k} {v}' for k, v in sorted(res['karten_je_set'].items()))}) · neuestes Set **{new}** · "
         f"{res['turnierdecks']} Turnierdecks.", "",
         "Zuordnung per Stichwort auf den Effektteil (Auslöser und Kosten abgetrennt), ein Satz kann mehrere "
         "Typen haben. \"Nicht verstanden\" ist die Zählung des "
         "Parsers (`Script.unparsed`) und damit eine **Untergrenze** der Lücke: Laut Rückwärtstest (#49) war von "
         "20 als verstanden gezählten Radiance-Karten nur 1 wirklich korrekt.", ""]
    if res["gold_datei"]:
        L += [f"Gold-Liste `{res['gold_datei']}`: {res['gold_karten_gefunden']} von {res['gold_karten_gesucht']} "
              "Karten gefunden (Liste aus #50, liegt noch nicht im Repo; Namen stehen in der JSON-Ergebnisdatei).", ""]
    else:
        L += ["Gold-Abdeckung: noch keine Gold-Liste (#50) vorhanden; Spalte leer, Nachtrag mit `--gold`.", ""]
    L += ["## Priorisierte Reihenfolge für Parser-Runden", "",
          "Priorität = Mittel aus (Karten mit nicht verstandenem Satz des Typs / alle Karten) und demselben "
          f"Anteil im neuesten Set ({new}; zählt in \"alle\" mit, also leicht stärker gewichtet). "
          "Turnier-Kopien: alle Karten des Typs, nicht nur die mit Lücke.", "",
          f"| Rang | Effekttyp | Karten (alle) | Anteil alle | Anteil {new} | Turnier-Kopien | nicht verstanden: Karten (davon {new}) | Gold-Karten | Priorität |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in res["typen"]:
        g = "–" if r["gold_karten"] is None else r["gold_karten"]
        L.append(f"| {r['rang'] or '–'} | {r['typ']} | {r['karten']} | {p(r['anteil_karten_alle'])} | "
                 f"{p(r['anteil_karten_neuestes_set'])} | {r['turnier_kopien']} | {r['nicht_verstanden_karten']} "
                 f"({r['nicht_verstanden_karten_neuestes_set']}) | {g} | {p(r['prioritaet'])} |")
    sonst = next((r for r in res["typen"] if r["typ"] == "Sonstiges"), None)
    if sonst:
        L += ["", f"**Nicht abgedeckt:** {sonst['karten']} Karten ({p(sonst['anteil_karten_alle'])}) haben mindestens "
              f"einen Satz ohne erkannten Typ, {sonst['nicht_verstanden_karten']} davon mit Lücke. Die Reihenfolge "
              "sagt über diesen Teil nichts; er besteht meist aus Regelausnahmen einzelner Karten."]
    L += ["", f"## Beispiele nicht verstandener Sätze ({new}, je Typ bis zu 3)", ""]
    for r in res["typen"][:12]:
        if r["beispiele_neuestes_set"]:
            L.append(f"- **{r['typ']}:** " + " · ".join(r["beispiele_neuestes_set"]))
    L.append("")
    return "\n".join(L)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Effekt-Inventur aller Sets (nur Analyse)")
    ap.add_argument("--gold", type=Path, help="Gold-Liste (#50) als JSON")
    ap.add_argument("--entwurf", action="store_true", help="nur Konsole, keine Ergebnisdatei")
    a = ap.parse_args(argv)
    res = inventur(a.gold)
    if a.entwurf:
        print(markdown(res))
        return 0
    if git("status", "--porcelain", "--", "scripts", "riftbound", "data"):
        sys.exit("Ungespeicherte Änderungen in scripts/, riftbound/ oder data/: erst committen.")
    short = git("rev-parse", "--short=7", "HEAD")
    res = {"commit": git("rev-parse", "HEAD"), "datum": dt.date.today().isoformat()} | res
    out = RESULTS / f"effekt_inventur_{short}.json"
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    print(f"-> {out.relative_to(ROOT)}, {out.with_suffix('.md').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
