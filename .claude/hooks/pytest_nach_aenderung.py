#!/usr/bin/env python3
"""PostToolUse-Hook: nach jeder Änderung an riftbound/*.py die Tests ausführen.

Schlagen Tests fehl, bekommt Claude die Ausgabe zurück (Exit-Code 2) und muss
den Fehler beheben, bevor es weitergeht.
"""
import json
import os
import re
import subprocess
import sys


def main() -> None:
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    inp = ev.get("tool_input") or {}
    pfad = (inp.get("file_path") or "").replace("\\", "/")
    if not re.search(r"(^|/)riftbound/[^/]+\.py$", pfad):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "--no-header"],
                       cwd=root, capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        print(f"pytest nach Änderung an {pfad} fehlgeschlagen:\n{r.stdout[-3000:]}{r.stderr[-1000:]}",
              file=sys.stderr)
        sys.exit(2)
    letzte = (r.stdout.strip().splitlines() or [""])[-1]
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                             "additionalContext": f"pytest: {letzte}"}}))


if __name__ == "__main__":
    main()
