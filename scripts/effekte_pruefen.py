"""Effektdaten prüfen (#86): data/effekte/<set>.json gegen data/effekte/schema.json und die Kartendaten.

Prüft je Set-Datei:
  1. Schema (JSON Schema 2020-12, eingebauter Prüfer für die genutzten Schlüsselwörter, ohne Abhängigkeit),
  2. jede Effektart hat eine _fx_-Funktion in der Engine,
  3. jede Karte des Sets aus den Kartendaten hat einen Eintrag, und jeder Eintrag passt zum aktuellen Kartentext,
  4. jede Regelnummer in "nicht_ausdrueckbar" steht in den Core Rules (docs/regeln/*.txt).

    python scripts/effekte_pruefen.py                # alle Set-Dateien prüfen
    python scripts/effekte_pruefen.py --bericht      # zusätzlich reports/nicht-ausdrueckbar.md schreiben
    python scripts/effekte_pruefen.py --check        # wie in der CI: Exit 1 bei jedem Fehler
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from riftbound.effektdaten import SCHEMA_FILE, name_key, set_dateien, text_key  # noqa: E402

REGELN = ROOT / "docs" / "regeln"
BERICHT = ROOT / "reports" / "nicht-ausdrueckbar.md"


# ---------- kleiner JSON-Schema-Prüfer (nur die Schlüsselwörter, die schema.json nutzt) ----------

_TYPEN = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def _typ_ok(wert, typ: str) -> bool:
    if typ == "integer":
        return isinstance(wert, int) and not isinstance(wert, bool)
    if typ == "number":
        return isinstance(wert, (int, float)) and not isinstance(wert, bool)
    return isinstance(wert, _TYPEN[typ])


def pruefe(wert, schema, wurzel: dict, pfad: str = "$") -> list[str]:
    """Fehlerliste (leer = gültig)."""
    if schema is True:
        return []
    if schema is False:
        return [f"{pfad}: nicht erlaubt"]
    fehler: list[str] = []
    if "$ref" in schema:
        ziel = wurzel
        for teil in schema["$ref"].lstrip("#/").split("/"):
            ziel = ziel[teil]
        fehler += pruefe(wert, ziel, wurzel, pfad)
    if "type" in schema:
        typen = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_typ_ok(wert, t) for t in typen):
            return fehler + [f"{pfad}: Typ {type(wert).__name__}, erwartet {'/'.join(typen)}"]
    if "const" in schema and wert != schema["const"]:
        fehler.append(f"{pfad}: {wert!r} != {schema['const']!r}")
    if "enum" in schema and wert not in schema["enum"]:
        fehler.append(f"{pfad}: {wert!r} nicht in {schema['enum'][:12]}")
    if isinstance(wert, (int, float)) and not isinstance(wert, bool) and "minimum" in schema and wert < schema["minimum"]:
        fehler.append(f"{pfad}: {wert} < {schema['minimum']}")
    if isinstance(wert, str):
        if len(wert) < schema.get("minLength", 0):
            fehler.append(f"{pfad}: leer")
        if "pattern" in schema and not re.search(schema["pattern"], wert):
            fehler.append(f"{pfad}: {wert!r} passt nicht zu {schema['pattern']}")
    if isinstance(wert, dict):
        props = schema.get("properties", {})
        for k in schema.get("required", []):
            if k not in wert:
                fehler.append(f"{pfad}: Pflichtfeld {k!r} fehlt")
        for k, v in wert.items():
            if "propertyNames" in schema:
                fehler += pruefe(k, schema["propertyNames"], wurzel, f"{pfad}.<{k}>")
            if k in props:
                fehler += pruefe(v, props[k], wurzel, f"{pfad}.{k}")
            elif "additionalProperties" in schema:
                fehler += pruefe(v, schema["additionalProperties"], wurzel, f"{pfad}.{k}")
    if isinstance(wert, list):
        if len(wert) < schema.get("minItems", 0) or len(wert) > schema.get("maxItems", 10 ** 9):
            fehler.append(f"{pfad}: Länge {len(wert)} außerhalb [{schema.get('minItems', 0)}, {schema.get('maxItems', '∞')}]")
        pre = schema.get("prefixItems", [])
        for i, v in enumerate(wert):
            if i < len(pre):
                fehler += pruefe(v, pre[i], wurzel, f"{pfad}[{i}]")
            elif "items" in schema:
                fehler += pruefe(v, schema["items"], wurzel, f"{pfad}[{i}]")
    for teil in schema.get("allOf", []):
        if "if" in teil:
            if not pruefe(wert, teil["if"], wurzel, pfad):
                fehler += pruefe(wert, teil.get("then", True), wurzel, pfad)
            elif "else" in teil:
                fehler += pruefe(wert, teil["else"], wurzel, pfad)
        else:
            fehler += pruefe(wert, teil, wurzel, pfad)
    return fehler


# ---------- inhaltliche Prüfungen ----------

def _regelnummern() -> set[str]:
    nums: set[str] = set()
    for t in REGELN.glob("*.txt"):
        nums |= set(re.findall(r"(?m)^\s*(\d{3}(?:\.\d+)*(?:\.[a-z](?:\.\d+)?)?)\.?\s", t.read_text(encoding="utf-8")))
    return nums


def _effekte(e: dict):
    for ev, effs in e.get("triggers", {}).items():
        yield from ((f"triggers.{ev}", k) for k, _ in effs)
    for i, ab in enumerate(e.get("abilities", [])):
        yield from ((f"abilities[{i}]", k) for k, _ in ab.get("effects", []))


def pruefe_set(path: Path, schema: dict, karten: dict, handler: set[str], regeln: set[str]) -> list[str]:
    daten = json.loads(path.read_text(encoding="utf-8"))
    fehler = [f"{path.name}: {f}" for f in pruefe(daten, schema, schema)]
    sid = daten.get("set", path.stem)
    eintraege = daten.get("karten", {})
    nach_key = {name_key(c.name): c for c in karten.values()}
    for name, e in eintraege.items():
        c = nach_key.get(name_key(name))
        if c is None:
            fehler.append(f"{path.name}: {name}: keine Karte dieses Namens in den Kartendaten")
            continue
        if text_key(e.get("text", "")) != text_key(c.text):
            fehler.append(f"{path.name}: {name}: Kartentext hat sich geändert, neu übersetzen")
        for wo, k in _effekte(e):
            if k not in handler:
                fehler.append(f"{path.name}: {name}: {wo}: Effektart {k!r} hat keine _fx_-Funktion")
        for lu in e.get("nicht_ausdrueckbar", []):
            if lu.get("regel") and lu["regel"] not in regeln:
                fehler.append(f"{path.name}: {name}: Regel {lu['regel']} nicht in docs/regeln/")
    vorhanden = {name_key(n) for n in eintraege}
    for c in karten.values():
        if c.set_id.lower() == sid.lower() and name_key(c.name) not in vorhanden:
            fehler.append(f"{path.name}: Karte {c.name!r} ({c.id}) fehlt")
    return fehler


def bericht(dateien: list[Path]) -> str:
    L = ["# Nicht ausdrückbare Kartentexte (#86)", "",
         "Was das Effekt-Schema (`data/effekte/schema.json`) oder die Engine noch nicht ausdrücken kann, je Karte mit",
         "Regelstelle aus `docs/regeln/`. Das ist die Liste fehlender Engine-Bausteine. Erzeugt von",
         "`python scripts/effekte_pruefen.py --bericht` aus `data/effekte/<set>.json`, nicht von Hand ändern.", ""]
    alle = []
    for path in dateien:
        daten = json.loads(path.read_text(encoding="utf-8"))
        for name, e in daten["karten"].items():
            for lu in e.get("nicht_ausdrueckbar", []):
                alle.append((daten["set"], name, lu))
    from collections import Counter
    zahl = Counter(lu["baustein"] for _, _, lu in alle)
    L += ["## Fehlende Bausteine nach Häufigkeit", "", "| Baustein | Karten |", "|---|---|"]
    L += [f"| {b} | {n} |" for b, n in zahl.most_common()]
    for path in dateien:
        daten = json.loads(path.read_text(encoding="utf-8"))
        ks = daten["karten"]
        voll = sum(1 for e in ks.values() if not e.get("nicht_ausdrueckbar") and "behandelt_in" not in e)
        L += ["", f"## Set {daten['set'].upper()}", "",
              f"{len(ks)} Karten, davon {voll} ohne Lücke übersetzt, "
              f"{sum('behandelt_in' in e for e in ks.values())} in eigenem Code (Legenden, Schlachtfelder).", "",
              "| Karte | Satz | Regel | Baustein |", "|---|---|---|---|"]
        for s, name, lu in alle:
            if s == daten["set"]:
                satz = lu["satz"].replace("|", "/")
                L.append(f"| {name} | {satz} | {lu['regel']} | {lu['baustein']} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="Exit 1 bei Fehlern (CI)")
    ap.add_argument("--bericht", action="store_true", help="reports/nicht-ausdrueckbar.md schreiben")
    args = ap.parse_args(argv)
    from riftbound.cards import load_cards
    from riftbound.engine import Game
    schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    karten = load_cards()
    handler = {n[4:] for n in dir(Game) if n.startswith("_fx_")}
    regeln = _regelnummern()
    dateien = set_dateien()
    fehler = []
    for path in dateien:
        f = pruefe_set(path, schema, karten, handler, regeln)
        n = len(json.loads(path.read_text(encoding="utf-8"))["karten"])
        print(f"{path.name}: {n} Karten, {len(f)} Fehler")
        fehler += f
    for f in fehler:
        print("  " + f)
    if args.bericht:
        BERICHT.write_text(bericht(dateien), encoding="utf-8")
        print(f"-> {BERICHT.relative_to(ROOT)}")
    return 1 if (fehler and args.check) else 0


if __name__ == "__main__":
    raise SystemExit(main())
