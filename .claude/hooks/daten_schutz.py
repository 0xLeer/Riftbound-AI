#!/usr/bin/env python3
"""PreToolUse-Hook: schützt data/history/ und die echten Turnierdaten.

Blockiert (Exit-Code 2):
  * Write/Edit/MultiEdit/NotebookEdit auf geschützte Dateien
  * Bash-Befehle, die geschützte Dateien löschen, verschieben, überschreiben
    oder in-place bearbeiten (rm, mv, cp ... ziel, >, tee, sed -i, truncate ...)
Erlaubt bleiben Lesen und die offiziellen Skripte (import_meta.py schreibt
meta_decks.json/meta_rows.json, meta_radar.py archiviert neue Matrizen).
"""
import json
import re
import sys

GESCHUETZT = [
    r"data/history(/|\b)",
    r"data/meta_top3\.json",
    r"data/meta_decks\.json",
    r"data/meta_rows\.json",
    r"data/meta_field\.json",
    r"data/winrate_matrix\.json",
]
SCHUTZ_RE = re.compile("|".join(GESCHUETZT))

PFAD = r"['\"]?[^\s;&|'\"]*(?:" + "|".join(GESCHUETZT) + ")"

# Zerstörende Operationen, bei denen JEDER geschützte Pfad zählt
LOESCHEN = re.compile(r"(^|[\s(])(rm|rmdir|unlink|shred|truncate|mv|tee|dd|ln)\s"
                      r"|sed\s+(-[a-zA-Z]*i|--in-place)|perl\s+-[a-zA-Z]*i"
                      r"|git\s+(rm|mv|clean)\b"
                      r"|\.(write_text|write_bytes|unlink|rmdir|rename|replace)\(|shutil\.(move|rmtree|copy)|os\.(remove|rename|replace)"
                      r"|open\([^)]*['\"][wax]")
# Umleitung mit geschütztem Ziel:  > data/...  oder  >> data/...
UMLEITUNG = re.compile(r">>?\s*" + PFAD)
# Kopieren mit geschütztem Ziel (letztes Argument)
KOPIE = re.compile(r"(^|[\s(])(cp|rsync|install)\s.*\s" + PFAD + r"\S*\s*$")


def gefaehrlich(teil: str) -> bool:
    if not SCHUTZ_RE.search(teil):
        return False
    return bool(LOESCHEN.search(teil) or UMLEITUNG.search(teil) or KOPIE.search(teil))


def blockieren(grund: str) -> None:
    print(f"Blockiert durch Daten-Schutz: {grund}. data/history/ und die echten "
          "Turnierdaten entstehen nur aus Browser-Exporten und scripts/import_meta.py.",
          file=sys.stderr)
    sys.exit(2)


def main() -> None:
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    tool = ev.get("tool_name", "")
    inp = ev.get("tool_input") or {}
    if tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        pfad = (inp.get("file_path") or inp.get("notebook_path") or "").replace("\\", "/")
        if SCHUTZ_RE.search(pfad):
            blockieren(f"{tool} auf {pfad}")
    elif tool == "Bash":
        cmd = inp.get("command", "")
        # Jede Teil-Anweisung einzeln prüfen: geschützter Pfad + zerstörende Operation
        for teil in re.split(r"&&|\|\||;|\n", cmd):
            if gefaehrlich(teil):
                blockieren(f"Befehl '{teil.strip()}'")


if __name__ == "__main__":
    main()
