#!/usr/bin/env python3
"""PreToolUse-Hook: Merges macht nur Kemal.

Blockiert (Exit-Code 2):
  * git merge / git pull, wenn der aktuelle Branch main ist
  * git push auf main (origin main, HEAD:main, refs/heads/main, oder Push vom Branch main)
  * gh pr merge, gh api .../pulls/<n>/merge, .../merges, .../auto_merge
  * Merge-Werkzeuge der GitHub-MCP-Server (Toolname enthält "merge", außer
    update_pull_request_branch, das nur main in den PR-Branch holt)
Erlaubt bleibt: main in den eigenen Feature-Branch mergen, auf Feature-Branches pushen.
"""
import json
import os
import re
import subprocess
import sys

MELDUNG = "Merges macht nur Kemal – melde stattdessen, dass der PR bereit ist."
HAUPT = r"(main|master)"


def blockieren(was: str) -> None:
    print(f"{MELDUNG} (blockiert: {was})", file=sys.stderr)
    sys.exit(2)


def aktueller_branch(cwd: str) -> str:
    try:
        return subprocess.run(["git", "branch", "--show-current"], cwd=cwd,
                              capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


def pruefe_befehl(cmd: str, cwd: str) -> None:
    for teil in re.split(r"&&|\|\||;|\n|\|", cmd):
        t = " ".join(teil.split())
        if not t:
            continue
        if re.search(r"\bgh\s+pr\s+merge\b", t):
            blockieren(t)
        if re.search(r"\bgh\s+api\b", t) and re.search(r"/pulls/\d+/(merge|ccr/auto_merge)\b|/merges\b|auto_merge", t):
            blockieren(t)
        m_push = re.search(r"\bgit\b.*\bpush\b(.*)", t)
        if m_push:
            rest = m_push.group(1)
            if re.search(rf"(^|[\s:/]){HAUPT}(\s|$)", rest) or re.search(rf"refs/heads/{HAUPT}\b", rest):
                blockieren(t)
            # Push ohne Ziel vom Branch main
            ziele = [a for a in rest.split() if not a.startswith("-")]
            if len(ziele) <= 1 and re.fullmatch(HAUPT, aktueller_branch(cwd)):
                blockieren(t + " (aktueller Branch ist main)")
        if re.search(r"\bgit\b.*\b(merge|pull)\b", t) and not re.search(r"\bmerge-base\b", t):
            if re.fullmatch(HAUPT, aktueller_branch(cwd)):
                blockieren(t + " (aktueller Branch ist main)")
            if re.search(rf"\bgit\s+(-C\s+\S+\s+)?checkout\s+{HAUPT}\b", cmd):
                blockieren(t + " (nach checkout main)")


def main() -> None:
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    tool = ev.get("tool_name", "")
    inp = ev.get("tool_input") or {}
    if tool == "Bash":
        pruefe_befehl(inp.get("command", ""), ev.get("cwd") or os.getcwd())
    elif tool.startswith("mcp__") and "merge" in tool.lower() and "update_pull_request_branch" not in tool:
        blockieren(tool)


if __name__ == "__main__":
    main()
