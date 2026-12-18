"""Strukturierte Effektdaten je Set (#86): data/effekte/<set>.json.

Jede Karte ist dort einzeln aus ihrem Kartentext und den Core Rules (docs/regeln/) in das
Script-Format von riftbound/effects.py übersetzt. Das Format legt data/effekte/schema.json fest,
geprüft wird mit scripts/effekte_pruefen.py.

Die Engine nutzt einen Eintrag nur, wenn sein "text" dem aktuellen Kartentext entspricht
(sonst wurde die Karte neu formuliert oder errata'd und muss neu übersetzt werden); dann
gewinnt er vor dem Regex-Parser. Dieses Modul hängt nur von der Standardbibliothek ab, damit
cards.py (Typ- und Keyword-Korrekturen) und effects.py (Script) es beide nutzen können.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

EFFEKT_DIR = Path(__file__).resolve().parent.parent / "data" / "effekte"
SCHEMA_FILE = EFFEKT_DIR / "schema.json"


def name_key(name: str) -> str:
    """Wie cards.card_key: 'Sett, The Boss' == 'Sett - The Boss'."""
    n = name.lower().replace("’", "'").replace(",", " -")
    return re.sub(r"[^a-z0-9]+", "", n)


def text_key(text: str) -> str:
    """Kartentext ohne Unterschiede in Leerraum und Typografie (Abgleich JSON <-> Kartendaten)."""
    t = (text or "").replace("’", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", t).strip()


def set_dateien(effekt_dir: Path = EFFEKT_DIR) -> list[Path]:
    return sorted(p for p in effekt_dir.glob("*.json") if p.name != SCHEMA_FILE.name)


@lru_cache(maxsize=None)
def alle_eintraege(effekt_dir: Path = EFFEKT_DIR) -> dict[str, dict]:
    """name_key -> Eintrag (mit "name" und "set") aus allen Set-Dateien."""
    out: dict[str, dict] = {}
    for path in set_dateien(effekt_dir):
        daten = json.loads(path.read_text(encoding="utf-8"))
        for name, e in daten.get("karten", {}).items():
            out[name_key(name)] = {**e, "name": name, "set": daten.get("set", path.stem)}
    return out


def eintrag(name: str, text: str) -> dict | None:
    """Eintrag für eine Karte, wenn vorhanden und aus demselben Kartentext übersetzt."""
    e = alle_eintraege().get(name_key(name))
    if e is None or text_key(e.get("text", "")) != text_key(text):
        return None
    return e
