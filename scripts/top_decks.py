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

Die Ratsche `MIN_KORREKT` gilt nur für den Datenstand, auf dem sie bestimmt wurde (`RATSCHE_STAND`, Fingerabdruck
der Top-Decks und ihrer Kartenplätze). Ändert ein Meta-Import die Top-Decks oder ihre Listen, meldet `--check` das
als Hinweis, und der Ausgangswert wird neu bestimmt. `PRUEF_KORREKT` gilt immer: Diese Karten werden auch geprüft,
wenn sie in keinem Top-Deck mehr stehen.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import signal
import subprocess
import sys
import threading
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from consensus_list import consensus  # noqa: E402
from matchups import matrix_key  # noqa: E402
from meta_radar import MIN_MATCHES, expected, load_matrix, tier  # noqa: E402

SCHWELLE_TIER = ("S", "A")
MIN_DECKS, MAX_DECKS = 6, 8

# Ratsche für die CI (nach Verbesserungen anheben): korrekte Kartenplätze über alle Top-Decks, gültig für den
# Datenstand RATSCHE_STAND (siehe datenstand()).
MIN_KORREKT = 67
RATSCHE_STAND = "c90b96218b79"
# Diese Karten bestehen alle Tests und dürfen nicht verloren gehen (nach Verbesserungen ergänzen).
PRUEF_KORREKT = ['Call to Glory', 'Fiora - Victorious', 'First Mate', 'Irresistible Faefolk', 'Kayle - Justified',
                 'Monastery of Hirana', 'Nidalee - Cat Form', 'Pillaged Armory', 'Pit Rookie', 'Punch First',
                 'Rengar - Trophy Hunter', 'Ruin Runner', 'Sabotage', 'Sett - The Boss', 'Sunken Temple',
                 'Valley of Idols', 'Vi - Peacekeeper']


# ---------- Top-Decks aus echten Daten ----------

ZEITGRENZE = 20.0   # Sekunden je Test: eine hängende Engine zählt als Absturz, statt die CI aufzuhalten
WENIG_LISTEN = 5    # Konsens-Listen aus weniger Turnierlisten sind unsicher (im Bericht markiert)


def matrix_name(legende: str) -> str:
    """'Sett, The Boss' (Turnierlisten) -> 'SETT' wie in data/winrate_matrix.json; gleiche Regeln wie
    `matchups.matrix_key` (Apostrophe, Jarvan IV, die zwei Legenden von Master Yi)."""
    return matrix_key(legende.replace(", ", " - ", 1))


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
    return "".join(ch for ch in name.replace(", ", " - ", 1).lower() if ch.isalnum())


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
    """Je Top-Deck die 44 Kartenplätze: {karte: Kopien} (Legende, Champion, Hauptdeck, Schlachtfelder).
    Ein Top-Deck ohne Turnierliste ist ein Fehler (sonst sänke der Nenner still)."""
    namen = legenden_namen()
    ohne = [d["matrix"] for d in top if d["matrix"] not in namen]
    if ohne:
        raise ValueError(f"Top-Decks ohne Turnierliste in data/meta_decks.json: {ohne}")
    out = []
    for d in top:
        leg = namen[d["matrix"]]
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


def datenstand(decks: list[dict]) -> str:
    """Fingerabdruck der Prüfgrundlage: Top-Decks und ihre Kartenplätze (ändert sich mit Meta-Importen)."""
    roh = json.dumps([[d["matrix"], sorted(d["plaetze"].items())] for d in decks], ensure_ascii=False)
    return hashlib.sha1(roh.encode("utf-8")).hexdigest()[:12]


# ---------- Prüfen ----------

class Zeitgrenze(Exception):
    pass


def _mit_zeitgrenze(fn, sekunden: float):
    """fn() ausführen; dauert es länger als `sekunden`, bricht Zeitgrenze ab (nur im Hauptthread mit SIGALRM)."""
    if not hasattr(signal, "setitimer") or threading.current_thread() is not threading.main_thread():
        return fn()

    def alarm(signum, frame):
        raise Zeitgrenze(f"Zeitgrenze {sekunden:g} s überschritten")

    alt = signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, sekunden)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, alt)


def _grund(ex: BaseException) -> str:
    """Meldung der Assertion, sonst die Zeile des fehlschlagenden asserts."""
    if str(ex):
        return str(ex)
    tb, zeile = ex.__traceback__, None
    while tb is not None:
        zeile, tb = tb.tb_lineno, tb.tb_next
    return f"assert ohne Meldung (Zeile {zeile})"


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
                _mit_zeitgrenze(fn, ZEITGRENZE)
            except AssertionError as ex:
                status, grund = "falsch", f"{fn.__name__}: {_grund(ex)}"
                break
            except Exception as ex:   # noqa: BLE001 – Engine stürzt ab, hängt oder kennt die Mechanik nicht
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
    in_decks = [ergebnis[c] for c in {c for d in decks for c in d["plaetze"]}]
    return {"plaetze": n, "geprueft": gepr, "korrekt": ok, "anteil": round(ok / n, 4) if n else 0.0,
            "karten": len(in_decks), "karten_korrekt": sum(r["status"] == "korrekt" for r in in_decks),
            "karten_geprueft": sum(r["status"] != "ohne Test" for r in in_decks), "je_deck": je_deck}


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


def gold_ueberschneidung(namen) -> dict[str, list[str]]:
    """Top-Deck-Karten, die auch im Gold-Set stehen (nur die Namen aus gold/auswahl.py, keine Gold-Tests),
    getrennt nach bekannten Sets und dem zurückgehaltenen Set."""
    from gold.auswahl import ZURUECK, auswahl
    namen = set(namen)
    out = {"bekannt": set(), "zurueckgehalten": set()}
    for s, n, _ in auswahl():
        if n in namen:
            out["zurueckgehalten" if s == ZURUECK else "bekannt"].add(n)
    return {k: sorted(v) for k, v in out.items()}


# ---------- Ausgabe ----------

def commit() -> str:
    """Kurzer Commit-Hash; mit '-dirty', wenn Code, Prüfset oder Daten nicht committet sind."""
    try:
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
                           capture_output=True, text=True).stdout.strip()
        sauber = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "riftbound", "pruefset", "scripts", "data",
                                 "gold"], cwd=ROOT).returncode == 0
        return h if sauber else f"{h}-dirty"
    except Exception:  # noqa: BLE001
        return "unbekannt"


def bericht(decks, ergebnis, z, bs, gold, stand: str) -> str:
    zeilen = [f"# Prüfset Top-Decks (Commit `{commit()}`, Datenstand `{stand}`)", "",
              "Kennzahl der Stufe 1 (#87): Anteil der Kartenplätze der Top-Decks, deren Karte alle Verhaltenstests "
              "laut Kartentext besteht (`pruefset/karten.py`). Plätze ohne Test zählen als nicht korrekt. "
              "Top-Decks: S- und A-Tier des Meta-Radars (echte Turnierpartien), Kartenplätze aus den Konsens-Listen.",
              "",
              f"**Gesamt: {z['korrekt']}/{z['plaetze']} Plätze korrekt ({z['anteil']:.1%}), "
              f"{z['geprueft']}/{z['plaetze']} geprüft; {z['karten_korrekt']} von {z['karten']} Karten korrekt, "
              f"{z['karten_geprueft']} mit Test.**", "",
              "| Deck | Legende | erwartete Siegquote | Meta-Anteil | Listen | geprüft | korrekt |",
              "|---|---|---|---|---|---|---|"]
    for d, x in zip(decks, z["je_deck"]):
        listen = f"{d['listen']} (wenige)" if d["listen"] < WENIG_LISTEN else str(d["listen"])
        zeilen.append(f"| {d['matrix'].title()} | {d['legende']} | {d['erwartet']:.1%} | {d['anteil']:.1%} | "
                      f"{listen} | {x['geprueft']}/{x['plaetze']} | {x['korrekt']}/{x['plaetze']} |")
    if any(d["listen"] < WENIG_LISTEN for d in decks):
        zeilen += ["", f"Konsens-Listen aus weniger als {WENIG_LISTEN} Turnierlisten sind unsicher: Einzelne Plätze "
                   "können sich mit dem nächsten Meta-Import verschieben."]
    kopien: Counter = Counter()
    for d in decks:
        kopien.update(d["plaetze"])
    zeilen += ["", "## Karten", "", "| Plätze | Karte | Status | Tests | Grund |", "|---|---|---|---|---|"]
    rang = {"falsch": 0, "absturz": 1, "korrekt": 2, "ohne Test": 3}
    in_decks = [n for n in ergebnis if n in kopien]
    for name in sorted(in_decks, key=lambda n: (rang[ergebnis[n]["status"]], -kopien[n], n)):
        r = ergebnis[name]
        grund = r["grund"].replace("|", "/").replace("\n", " ")
        zeilen.append(f"| {kopien[name]} | {name} | {r['status']} | {r['tests']} | {grund} |")
    zeilen += ["", "## Fehlende Bausteine nach Kopien in den Top-Decks", ""]
    if bs:
        zeilen += ["| Kopien | Baustein | Karten |", "|---|---|---|"]
        zeilen += [f"| {n} | {b} | {', '.join(k)} |" for b, n, k in bs]
    else:
        zeilen.append("Noch keine Effektdaten in `data/effekte/` (kommen mit #86).")
    bek, zur = gold["bekannt"], gold["zurueckgehalten"]
    zeilen += ["", "## Überschneidung mit dem Gold-Set", "",
               f"{len(bek) + len(zur)} Top-Deck-Karten stehen auch im Gold-Set (nur Namen aus `gold/auswahl.py`, "
               "die Gold-Tests werden hier nicht gelesen). Arbeit an diesen Karten verbessert auch ihren Gold-Test; "
               "für sie ist der Gold-Wert kein unabhängiger Prüfwert mehr.", "",
               f"- bekannte Sets ({len(bek)}): {', '.join(bek) or 'keine'}",
               f"- zurückgehaltenes Set ({len(zur)}): {', '.join(zur) or 'keine'}. Für diese Karten gilt die Regel, "
               "dass Parser-Runden nicht gezielt für zurückgehaltene Gold-Karten gebaut werden; wie Stufe 1 mit ihnen "
               "umgeht, entscheidet Kemal.", ""]
    return "\n".join(zeilen)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--karte", default=None)
    ap.add_argument("-v", action="store_true", help="Gründe ausgeben")
    a = ap.parse_args(argv)

    from riftbound.cards import load_cards
    bekannt = {c.name for c in load_cards().values()}
    try:
        decks = pruefplaetze(top_decks(), bekannt)
    except ValueError as ex:
        print(f"FEHLER: {ex}")
        return 1
    namen = {c for d in decks for c in d["plaetze"]}
    fehlt = sorted(n for n in namen if n not in bekannt)
    if fehlt:
        print(f"FEHLER: Karten der Top-Decks fehlen in den Karten-Daten: {fehlt}")
        return 1
    if a.karte:
        for name, r in lauf(namen | {a.karte}, nur=a.karte).items():
            print(name, r)
        return 0
    ergebnis = lauf(namen | set(PRUEF_KORREKT))
    z = kennzahl(decks, ergebnis)
    stand = datenstand(decks)
    print(f"Prüfset Top-Decks (Commit {commit()}, Datenstand {stand}): {z['korrekt']}/{z['plaetze']} Plätze korrekt "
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
        if stand != RATSCHE_STAND:
            print(f"HINWEIS: Top-Decks oder Konsens-Listen haben sich geändert (Datenstand {stand}, Ratsche bestimmt "
                  f"für {RATSCHE_STAND}). MIN_KORREKT gilt nur für ihren Datenstand: Ausgangswert neu bestimmen "
                  "(python scripts/top_decks.py) und MIN_KORREKT/RATSCHE_STAND anpassen.")
        elif z["korrekt"] < MIN_KORREKT:
            print(f"FEHLER: {z['korrekt']} korrekte Plätze < Untergrenze {MIN_KORREKT}")
            rc = 1
        verloren = sorted(n for n in PRUEF_KORREKT if ergebnis[n]["status"] != "korrekt")
        if verloren:
            print(f"FEHLER: früher korrekte Prüfset-Karten scheitern jetzt: {verloren}")
            for n in verloren:
                print(f"  {n}: {ergebnis[n]['grund']}")
            rc = 1
        if rc == 0:
            print(f"OK: keine der {len(PRUEF_KORREKT)} korrekten Prüfset-Karten verloren"
                  + (f", Untergrenze {MIN_KORREKT} gehalten" if stand == RATSCHE_STAND else ""))
        return rc
    c = commit()
    if c.endswith("-dirty") or c == "unbekannt":
        print("Stand nicht committet: kein Bericht nach results/ geschrieben (erst committen, dann neu starten).")
        return 0
    bs = bausteine(decks)
    gold = gold_ueberschneidung(namen)
    (ROOT / "results" / f"top_decks_{c}.json").write_text(json.dumps(
        {"commit": c, "datenstand": stand, "kennzahl": z, "decks": decks,
         "karten": {n: r for n, r in ergebnis.items() if n in namen},
         "bausteine": [{"baustein": b, "kopien": n, "karten": k} for b, n, k in bs], "gold_ueberschneidung": gold},
        ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "results" / f"top_decks_{c}.md").write_text(bericht(decks, ergebnis, z, bs, gold, stand),
                                                         encoding="utf-8")
    print(f"-> results/top_decks_{c}.md/.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
