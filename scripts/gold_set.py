"""Gold-Kennzahl der Stufe 2 (#50): Anteil korrekt ausgeführter Gold-Karten.

60 Karten (gold/karten.py), je 20 aus Origins und Vendetta (bekannte Sets) und Radiance
(neuestes Set, zurückgehalten). Jede Karte hat einen Test des Spielverhaltens laut Kartentext.
Hauptkennzahl: Anteil bestandener Tests, getrennt nach bekannten Sets und zurückgehaltenem Set.

    python scripts/gold_set.py                 # Bericht, schreibt results/gold_<commit>.json
    python scripts/gold_set.py --check         # CI: keine Gold-Karte darf gegenüber MIN_GOLD verloren gehen
    python scripts/gold_set.py --karte "Rebuke" -v   # eine Karte mit Fehlermeldung
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from gold.auswahl import BEKANNT, ZURUECK, auswahl  # noqa: E402
from gold.harness import Tisch  # noqa: E402
from gold.karten import GOLD  # noqa: E402

# Untergrenze (Ratsche) für die CI: Anzahl bestandener Gold-Tests je Gruppe. Nach Verbesserungen anheben.
MIN_GOLD = {"bekannt": 12, "zurueckgehalten": 3}
# Diese Karten liefen beim Ausgangswert korrekt und dürfen nicht verloren gehen (nach Verbesserungen ergänzen).
GOLD_KORREKT = ['Acceleration Gate', 'Ahri - Alluring', 'Crackshot Corsair', 'Find Your Center', 'Imperial Decree', 'Mel - Defiant Soul', 'Mournful Spirit', 'Pit Rookie', 'Rebuke', 'Seal of Strength', 'Shadow Fiend', 'Sprite Mother', 'Steadfast Outrider', 'The Good Stuff', 'Treasure Trove']


def lauf(nur: str | None = None) -> list[dict]:
    out = []
    for e in GOLD:
        if nur and e["name"] != nur:
            continue
        try:
            e["test"](Tisch())
            status, grund = "korrekt", ""
        except AssertionError as ex:
            status, grund = "falsch", str(ex) or traceback.format_exc(limit=1).strip().splitlines()[-1]
        except Exception as ex:   # noqa: BLE001 – Engine stürzt ab oder kennt die Mechanik nicht
            status, grund = "absturz", f"{type(ex).__name__}: {ex}"
        out.append({"set": e["set"], "name": e["name"], "status": status, "grund": grund[:200]})
    return out


def zusammenfassung(ergebnisse: list[dict]) -> dict:
    def anteil(rs):
        n = len(rs)
        k = sum(r["status"] == "korrekt" for r in rs)
        return {"korrekt": k, "n": n, "anteil": round(k / n, 4) if n else 0.0}
    bek = [r for r in ergebnisse if r["set"] in BEKANNT]
    zur = [r for r in ergebnisse if r["set"] == ZURUECK]
    return {"bekannt": anteil(bek), "zurueckgehalten": anteil(zur), "gesamt": anteil(ergebnisse),
            "je_set": {s: anteil([r for r in ergebnisse if r["set"] == s]) for s in (*BEKANNT, ZURUECK)}}


def commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, check=True,
                              capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "unbekannt"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--karte", default=None)
    ap.add_argument("-v", action="store_true", help="Gründe ausgeben")
    ap.add_argument("--out", default=None, help="JSON-Datei (Standard results/gold_<commit>.json)")
    a = ap.parse_args(argv)

    namen = [e["name"] for e in GOLD]
    soll = [n for _, n, _ in auswahl()]
    if sorted(namen) != sorted(soll):
        print("FEHLER: gold/karten.py passt nicht zur Auswahl in gold/auswahl.py")
        print("  fehlt:", sorted(set(soll) - set(namen)), " zu viel:", sorted(set(namen) - set(soll)))
        return 1
    ergebnisse = lauf(a.karte)
    if a.karte:
        for r in ergebnisse:
            print(r)
        return 0
    z = zusammenfassung(ergebnisse)
    print(f"Gold-Kennzahl (Commit {commit()}): bekannte Sets {z['bekannt']['korrekt']}/{z['bekannt']['n']} "
          f"({z['bekannt']['anteil']:.0%}), zurückgehaltenes Set {ZURUECK} "
          f"{z['zurueckgehalten']['korrekt']}/{z['zurueckgehalten']['n']} ({z['zurueckgehalten']['anteil']:.0%})")
    if a.v:
        for r in ergebnisse:
            print(f"  {r['set']} {r['status']:8s} {r['name']}: {r['grund']}")
    if a.check:
        rc = 0
        for gruppe, minimum in MIN_GOLD.items():
            if z[gruppe]["korrekt"] < minimum:
                print(f"FEHLER: {gruppe} {z[gruppe]['korrekt']} < Untergrenze {minimum}")
                rc = 1
        verloren = sorted(set(GOLD_KORREKT) - {r["name"] for r in ergebnisse if r["status"] == "korrekt"})
        if verloren:
            print(f"FEHLER: früher korrekte Gold-Karten scheitern jetzt: {verloren}")
            rc = 1
        if rc == 0:
            print(f"OK: Gold-Untergrenzen gehalten {MIN_GOLD}, keine korrekte Gold-Karte verloren")
        return rc
    out = Path(a.out) if a.out else ROOT / "results" / f"gold_{commit()}.json"
    out.write_text(json.dumps({"commit": commit(), "zusammenfassung": z, "karten": ergebnisse},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"-> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
