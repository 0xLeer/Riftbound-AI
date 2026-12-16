#!/usr/bin/env python3
"""PreToolUse-Hook: Claude darf nichts nach main mergen. Merges macht nur Kemal.

Blockiert (Exit-Code 2):
  * git merge / git pull / git rebase / git cherry-pick / git am, solange main
    (oder master) ausgecheckt ist, auch nach "git checkout main && ..."
  * git push auf main: "git push origin main", "HEAD:main", "refs/heads/main",
    "--all", "--mirror" oder ein git push ohne Ziel, während main ausgecheckt ist
  * gh pr merge (auch --auto)
  * Merge-Aufrufe über die GitHub-API, egal mit welchem Werkzeug (gh api, curl ...):
    /pulls/<n>/merge, /merges, auto_merge, GraphQL mergePullRequest und
    enablePullRequestAutoMerge
  * GitHub-MCP-Werkzeuge, deren Name "merge" enthält (z. B. merge_pull_request).
    Ausnahme: update_pull_request_branch holt main in den PR-Zweig, das ist kein
    Merge nach main.
Erlaubt bleiben Arbeit auf eigenen Zweigen, Pushen dorthin und das Öffnen von PRs.
"""
import json
import os
import re
import subprocess
import sys

MELDUNG = "Merges macht nur Kemal – melde stattdessen, dass der PR bereit ist."

HAUPT = r"(?:main|master)"
# Zweig-Ziel in einem Refspec: main, HEAD:main, +x:refs/heads/main ...
HAUPT_ZIEL = re.compile(r"^\+?(?:[^:\s]*:)?(?:refs/heads/)?" + HAUPT + r"$")
# Git-Befehle, die in den ausgecheckten Zweig hineinmergen
MERGE_BEFEHLE = {"merge", "pull", "rebase", "cherry-pick", "am"}
# Merge-Endpunkte der GitHub-API (REST und GraphQL)
API_MERGE = re.compile(
    r"/pulls/\d+/merge\b|/merges\b|\bauto_merge\b"
    r"|\bmergePullRequest\b|\benablePullRequestAutoMerge\b",
    re.IGNORECASE,
)
# gh pr merge, auch mit Optionen dazwischen (gh -R x/y pr merge 3)
GH_PR_MERGE = re.compile(r"\bgh\b(?:\s+-\S+(?:\s+\S+)?)*\s+pr\s+merge\b")
# MCP-Werkzeuge mit "merge" im Namen, die nicht nach main mergen
MCP_ERLAUBT = {"update_pull_request_branch"}


def blockieren(grund: str) -> None:
    print(f"Blockiert durch Merge-Sperre ({grund}). {MELDUNG}", file=sys.stderr)
    sys.exit(2)


def aktueller_zweig(cwd: str) -> str:
    try:
        # symbolic-ref klappt auch in einem Repo ohne Commits (anders als rev-parse)
        r = subprocess.run(["git", "symbolic-ref", "--short", "-q", "HEAD"], cwd=cwd or None,
                           capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def git_teile(teil: str):
    """Liefert (Unterbefehl, Argumente, Verzeichnis aus -C) für 'git [-C x] <cmd> ...'."""
    worte = teil.split()
    for i, w in enumerate(worte):
        if os.path.basename(w) == "git":
            rest, verz = worte[i + 1:], None
            while rest and rest[0].startswith("-"):
                opt = rest.pop(0)
                if opt in ("-C", "-c", "--git-dir", "--work-tree") and rest:
                    wert = rest.pop(0)
                    if opt == "-C":
                        verz = wert
            if rest:
                return rest[0], rest[1:], verz
    return None


def push_auf_main(args, zweig: str) -> bool:
    ziele = [a for a in args if not a.startswith("-")]
    if any(a in ("--all", "--mirror") for a in args):
        return True
    # Erstes Nicht-Options-Argument ist das Remote, der Rest sind Refspecs
    refspecs = ziele[1:]
    if not refspecs:
        return bool(re.fullmatch(HAUPT, zweig))
    return any(HAUPT_ZIEL.match(r.strip("'\"")) for r in refspecs)


def pruefe_bash(cmd: str, cwd: str) -> None:
    if GH_PR_MERGE.search(cmd):
        blockieren("gh pr merge")
    if API_MERGE.search(cmd) and re.search(r"\b(gh|curl|wget|http|python3?)\b", cmd):
        blockieren("Merge über die GitHub-API")
    zweig = aktueller_zweig(cwd)
    for teil in re.split(r"&&|\|\||;|\||\n", cmd):
        cd = re.match(r"\s*cd\s+(\S+)\s*$", teil)
        if cd:  # Verzeichniswechsel: dort gilt der dort ausgecheckte Zweig
            cwd = os.path.join(cwd, os.path.expanduser(cd.group(1).strip("'\"")))
            zweig = aktueller_zweig(cwd)
            continue
        gt = git_teile(teil)
        if not gt:
            continue
        befehl, args, verz = gt
        if verz:
            zweig = aktueller_zweig(os.path.join(cwd, verz))
        if befehl in ("checkout", "switch"):
            ziel = [a for a in args if not a.startswith("-")]
            if ziel:
                zweig = ziel[-1] if "-b" not in args and "-c" not in args else ziel[0]
        elif befehl in MERGE_BEFEHLE and re.fullmatch(HAUPT, zweig):
            blockieren(f"git {befehl} auf {zweig}")
        elif befehl == "push" and push_auf_main(args, zweig):
            blockieren("git push auf main")


def main() -> None:
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    tool = ev.get("tool_name", "")
    inp = ev.get("tool_input") or {}
    if tool == "Bash":
        pruefe_bash(inp.get("command", ""), ev.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR", ""))
    elif tool.startswith("mcp__") and "merge" in tool.lower():
        if tool.split("__")[-1] not in MCP_ERLAUBT:
            blockieren(f"Werkzeug {tool}")


if __name__ == "__main__":
    main()
