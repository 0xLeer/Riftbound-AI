"""Prüfset der Top-Decks (#87): Kennzahl der Stufe 1 "Top-Decks regelgetreu".

Top-Decks kommen aus echten Daten: S- und A-Tier des Meta-Radars (erwartete Siegquote gegen das Feld ab 53 %,
mindestens 200 Partien), mindestens 6 und höchstens 8 Decks. Prüfgegenstand je Deck sind 44 Kartenplätze:
Legende, Champion, Konsens-Hauptdeck (39 Kopien, `consensus_list.py`) und die drei Schlachtfelder.
Jede Karte hat Verhaltenstests in `pruefset/karten.py` (laut Kartentext und `docs/regeln/`).

Kennzahl: Anteil der Kartenplätze, deren Karte alle Tests besteht. Plätze ohne Test zählen als nicht korrekt
(Spalte "geprüft" zeigt, wie viele schon einen Test haben).

    python scripts/top_decks.py               # Bericht -> results/top_decks_<commit>.md/.json
    python scripts/top_decks.py -v            # zusätzlich Gründe je fehlschlagender Karte
    python scripts/top_decks.py --karte "Pit Rookie"
    python scripts/top_decks.py --check       # CI: keine korrekte Karte verloren, Untergrenze gehalten
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from consensus_list import consensus  # noqa: E402
from meta_radar import MIN_MATCHES, expected, load_matrix, tier  # noqa: E402

SCHWELLE_TIER = ("S", "A")
MIN_DECKS, MAX_DECKS = 6, 8

# Ratsche für die CI (nach Verbesserungen anheben): korrekte Kartenplätze über alle Top-Decks.
MIN_KORREKT = 62
# Diese Karten bestanden beim Ausgangswert alle Tests und dürfen nicht verloren gehen (nach Verbesserungen ergänzen).
PRUEF_KORREKT = ['Call to Glory', 'First Mate', 'Irresistible Faefolk', 'Kayle - Justified', 'Monastery of Hirana',
                 'Nidalee - Cat Form', 'Pillaged Armory', 'Pit Rookie', 'Punch First', 'Ruin Runner', 'Sabotage',
                 'Sett - The Boss', 'Showstopper', 'Sunken Temple', 'Vi - Peacekeeper']


# ---------- Top-Decks aus echten Daten ----------

def matrix_name(legende: str) -> str:
    """'Sett, The Boss' -> 'SETT' wie in data/winrate_matrix.json; Master Yi hat zwei Legenden."""
    champ, _, titel = legende.partition(", ")
    if champ == "Master Yi" and titel.startswith("Wuju Master"):
        return "MASTER YI #2"
    return re.sub(r"[^A-Z' #0-9]", "", champ.upper()).replace("JARVAN IV", "JARVANIV")


def top_decks(matrix: Path | None = None) -> list[dict]:
    """S- und A-Tier, mindestens MIN_DECKS (mit den nächstbesten aufgefüllt), höchstens MAX_DECKS."""
    _, H, rows, share = load_matrix(matrix or ROOT / "data" / "winrate_matrix.json")
    ex = expected(H, rows, share)
    rang = sorted((k for k in ex if rows[k]["overall"]["n"] >= MIN_MATCHES), key=lambda k: -ex[k])
    top = [k for k in rang if tier(ex[k]) in SCHWELLE_TIER][:MAX_DECKS]
    if len(top) < MIN_DECKS:
        top = rang[:MIN_DECKS]
    return [{"matrix": k, "erwartet": round(ex[k], 4), "tier": tier(ex[k]), "anteil": round(share[k], 4),
             "partien": rows[k]["overall"]["n"]} for k in top]


def legenden_namen() -> dict[str, str]:
    """Matrix-Name -> häufigster Legenden-Name in den Turnierlisten ('SETT' -> 'Sett, The Boss')."""
    decks = json.loads((ROOT / "data" / "meta_decks.json").read_text(encoding="utf-8"))["decks"]
    zahl: dict[str, Counter] = defaultdict(Counter)
    for r in decks:
        leg = r["sections"].get("legend")
        if leg:
            zahl[matrix_name(leg[0][1])][leg[0][1]] += 1
    return {k: c.most_common(1)[0][0] for k, c in zahl.items()}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.replace(", ", " - ", 1).lower())


def karten_name(name: str, bekannt) -> str:
    """Turnierlisten schreiben 'Sett, Kingpin' oder 'Reksai, Void Burrower', die Karten-Daten 'Sett - Kingpin'
    und 'Rek'Sai - Void Burrower'."""
    if name in bekannt:
        return name
    alt = name.replace(", ", " - ", 1)
    if alt in bekannt:
        return alt
    treffer = [b for b in bekannt if _norm(b) == _norm(name)]
    return treffer[0] if len(treffer) == 1 else name


def pruefplaetze(top: list[dict], bekannt) -> list[dict]:
    """Je Top-Deck die 44 Kartenplätze: {karte: Kopien} (Legende, Champion, Hauptdeck, Schlachtfelder)."""
    namen = legenden_namen()
    out = []
    for d in top:
        leg = namen.get(d["matrix"])
        if leg is None:
            continue
        c = consensus(leg)
        plaetze: Counter = Counter()
        plaetze[karten_name(leg, bekannt)] += 1
        plaetze[karten_name(c["champion"], bekannt)] += 1
        for k, n in c["main"].items():
            plaetze[karten_name(k, bekannt)] += n
        for bf in c["battlefields"]:
            plaetze[karten_name(bf, bekannt)] += 1
        out.append({**d, "legende": karten_name(leg, bekannt), "listen": c["lists"], "plaetze": dict(plaetze)})
    return out


# ---------- Prüfen ----------

def lauf(namen, nur: str | None = None) -> dict[str, dict]:
    from pruefset.karten import TESTS
    out = {}
    for name in sorted(namen):
        if nur and name != nur:
            continue
        tests = TESTS.get(name)
        if not tests:
            out[name] = {"status": "ohne Test", "tests": 0, "grund": ""}
            continue
        status, grund = "korrekt", ""
        for fn in tests:
            try:
                fn()
            except AssertionError as ex:
                status, grund = "falsch", f"{fn.__name__}: {ex or traceback.format_exc(limit=1).splitlines()[-1]}"
                break
            except Exception as ex:   # noqa: BLE001 – Engine stürzt ab oder kennt die Mechanik nicht
                status, grund = "absturz", f"{fn.__name__}: {type(ex).__name__}: {ex}"
                break
        out[name] = {"status": status, "tests": len(tests), "grund": grund[:240]}
    return out


def kennzahl(decks: list[dict], ergebnis: dict[str, dict]) -> dict:
    je_deck = []
    for d in decks:
        n = sum(d["plaetze"].values())
        gepr = sum(k for c, k in d["plaetze"].items() if ergebnis[c]["status"] != "ohne Test")
        ok = sum(k for c, k in d["plaetze"].items() if ergebnis[c]["status"] == "korrekt")
        je_deck.append({"matrix": d["matrix"], "legende": d["legende"], "plaetze": n, "geprueft": gepr, "korrekt": ok})
    n = sum(x["plaetze"] for x in je_deck)
    gepr = sum(x["geprueft"] for x in je_deck)
    ok = sum(x["korrekt"] for x in je_deck)
    karten = len(ergebnis)
    return {"plaetze": n, "geprueft": gepr, "korrekt": ok, "anteil": round(ok / n, 4) if n else 0.0,
            "karten": karten, "karten_korrekt": sum(r["status"] == "korrekt" for r in ergebnis.values()),
            "karten_geprueft": sum(r["status"] != "ohne Test" for r in ergebnis.values()), "je_deck": je_deck}


def bausteine(decks: list[dict]) -> list[tuple[str, int, list[str]]]:
    """Fehlende Bausteine laut data/effekte/<set>.json (#86), gewichtet nach Kopien in den Top-Decks."""
    effekte = {}
    for f in sorted((ROOT / "data" / "effekte").glob("*.json")):
        if f.name == "schema.json":
            continue
        effekte.update(json.loads(f.read_text(encoding="utf-8")).get("karten", {}))
    kopien: Counter = Counter()
    for d in decks:
        kopien.update(d["plaetze"])
    gewicht: Counter = Counter()
    karten = defaultdict(list)
    for name, n in kopien.items():
        for e in (effekte.get(name) or {}).get("nicht_ausdrueckbar", []):
            gewicht[e["baustein"]] += n
            karten[e["baustein"]].append(f"{name} ({n})")
    return [(b, n, karten[b]) for b, n in gewicht.most_common()]


def gold_ueberschneidung(namen) -> list[str]:
    """Top-Deck-Karten, die auch im Gold-Set stehen: deren Gold-Teilwert ist nicht mehr unabhängig."""
    from gold.auswahl import auswahl
    gold = {n for _, n, _ in auswahl()}
    return sorted(gold & set(namen))


# ---------- Ausgabe ----------

def commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
                              capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unbekannt"


def bericht(decks, ergebnis, z, bs, gold) -> str:
    zeilen = [f"# Prüfset Top-Decks (Commit `{commit()}`)", "",
              "Kennzahl der Stufe 1 (#87): Anteil der Kartenplätze der Top-Decks, deren Karte alle Verhaltenstests "
              "laut Kartentext besteht (`pruefset/karten.py`). Plätze ohne Test zählen als nicht korrekt.", "",
              f"**Gesamt: {z['korrekt']}/{z['plaetze']} Plätze korrekt ({z['anteil']:.1%}), "
              f"{z['geprueft']}/{z['plaetze']} geprüft; {z['karten_korrekt']} von {z['karten']} Karten korrekt, "
              f"{z['karten_geprueft']} mit Test.**", "",
              "| Deck | Legende | erwartete Siegquote | Meta-Anteil | Listen | geprüft | korrekt |",
              "|---|---|---|---|---|---|---|"]
    for d, x in zip(decks, z["je_deck"]):
        zeilen.append(f"| {d['matrix'].title()} | {d['legende']} | {d['erwartet']:.1%} | {d['anteil']:.1%} | "
                      f"{d['listen']} | {x['geprueft']}/{x['plaetze']} | {x['korrekt']}/{x['plaetze']} |")
    kopien: Counter = Counter()
    for d in decks:
        kopien.update(d["plaetze"])
    zeilen += ["", "## Karten", "", "| Plätze | Karte | Status | Tests | Grund |", "|---|---|---|---|---|"]
    rang = {"falsch": 0, "absturz": 1, "korrekt": 2, "ohne Test": 3}
    for name in sorted(ergebnis, key=lambda n: (rang[ergebnis[n]["status"]], -kopien[n], n)):
        r = ergebnis[name]
        grund = r["grund"].replace("|", "/").replace("\n", " ")
        zeilen.append(f"| {kopien[name]} | {name} | {r['status']} | {r['tests']} | {grund} |")
    zeilen += ["", "## Fehlende Bausteine nach Kopien in den Top-Decks", ""]
    if bs:
        zeilen += ["| Kopien | Baustein | Karten |", "|---|---|---|"]
        zeilen += [f"| {n} | {b} | {', '.join(k)} |" for b, n, k in bs]
    else:
        zeilen.append("Noch keine Effektdaten in `data/effekte/` (kommen mit #86).")
    zeilen += ["", "## Überschneidung mit dem Gold-Set", "",
               f"{len(gold)} Top-Deck-Karten stehen auch im Gold-Set: {', '.join(gold) or 'keine'}. "
               "Arbeit an diesen Karten verbessert auch ihren Gold-Test; für sie ist der Gold-Wert kein "
               "unabhängiger Prüfwert mehr.", ""]
    return "\n".join(zeilen)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--karte", default=None)
    ap.add_argument("-v", action="store_true", help="Gründe ausgeben")
    a = ap.parse_args(argv)

    from riftbound.cards import load_cards
    bekannt = {c.name for c in load_cards().values()}
    decks = pruefplaetze(top_decks(), bekannt)
    namen = {c for d in decks for c in d["plaetze"]}
    fehlt = sorted(n for n in namen if n not in bekannt)
    if fehlt:
        print(f"FEHLER: Karten der Top-Decks fehlen in den Karten-Daten: {fehlt}")
        return 1
    if a.karte:
        for name, r in lauf(namen | {a.karte}, nur=a.karte).items():
            print(name, r)
        return 0
    ergebnis = lauf(namen)
    z = kennzahl(decks, ergebnis)
    print(f"Prüfset Top-Decks (Commit {commit()}): {z['korrekt']}/{z['plaetze']} Plätze korrekt "
          f"({z['anteil']:.1%}), {z['geprueft']}/{z['plaetze']} geprüft, "
          f"Karten {z['karten_korrekt']}/{z['karten']} korrekt")
    for x in z["je_deck"]:
        print(f"  {x['matrix']:10s} geprüft {x['geprueft']:2d}/{x['plaetze']}  korrekt {x['korrekt']:2d}/{x['plaetze']}")
    if a.v:
        for name, r in sorted(ergebnis.items()):
            if r["status"] in ("falsch", "absturz"):
                print(f"  {r['status']:8s} {name}: {r['grund']}")
    if a.check:
        rc = 0
        if z["korrekt"] < MIN_KORREKT:
            print(f"FEHLER: {z['korrekt']} korrekte Plätze < Untergrenze {MIN_KORREKT}")
            rc = 1
        verloren = sorted(n for n in PRUEF_KORREKT if ergebnis.get(n, {}).get("status") != "korrekt")
        if verloren:
            print(f"FEHLER: früher korrekte Prüfset-Karten scheitern jetzt: {verloren}")
            rc = 1
        if rc == 0:
            print(f"OK: Untergrenze {MIN_KORREKT} gehalten, keine korrekte Prüfset-Karte verloren")
        return rc
    bs = bausteine(decks)
    gold = gold_ueberschneidung(namen)
    c = commit()
    (ROOT / "results" / f"top_decks_{c}.json").write_text(json.dumps(
        {"commit": c, "kennzahl": z, "decks": decks, "karten": ergebnis,
         "bausteine": [{"baustein": b, "kopien": n, "karten": k} for b, n, k in bs], "gold_ueberschneidung": gold},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "results" / f"top_decks_{c}.md").write_text(bericht(decks, ergebnis, z, bs, gold), encoding="utf-8")
    print(f"-> results/top_decks_{c}.md/.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
