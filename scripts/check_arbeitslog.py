"""CI-Prüfung: Ändert ein PR Code in riftbound/ oder scripts/, braucht er einen neuen
Eintrag in reports/arbeitslog.md (Regel in CLAUDE.md).

Ein neuer Eintrag ist eine im PR hinzugefügte Überschrift "## ..." in reports/arbeitslog.md.

    python scripts/check_arbeitslog.py --base origin/main
"""
import argparse
import subprocess
import sys

LOG = "reports/arbeitslog.md"
GEPRUEFTE_ORDNER = ("riftbound/", "scripts/")


def braucht_eintrag(dateien):
    """Geänderte Dateien, die einen Arbeitslog-Eintrag verlangen."""
    return sorted(d for d in dateien if d.startswith(GEPRUEFTE_ORDNER))


def hat_neuen_eintrag(log_diff):
    """True, wenn der Diff von reports/arbeitslog.md eine neue '## '-Überschrift hinzufügt."""
    for zeile in log_diff.splitlines():
        if zeile.startswith("+## "):
            return True
    return False


def pruefe(dateien, log_diff):
    """(ok, meldung) für die Liste geänderter Dateien und den Diff des Arbeitslogs."""
    code = braucht_eintrag(dateien)
    if not code:
        return True, "Keine Änderung in riftbound/ oder scripts/: kein Arbeitslog-Eintrag nötig."
    if hat_neuen_eintrag(log_diff):
        return True, f"Arbeitslog-Eintrag vorhanden ({len(code)} Code-Dateien geändert)."
    liste = "\n".join(f"  - {d}" for d in code)
    return False, (
        f"Dieser PR ändert Code, enthält aber keinen neuen Eintrag in {LOG}:\n{liste}\n"
        f"Bitte einen Eintrag ('## JJJJ-MM-TT · #<Issue> / PR #<nr> · <Titel>') nach der "
        f"Vorlage in {LOG} ergänzen."
    )


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="origin/main", help="Vergleichsstand (Basis des PRs)")
    a = ap.parse_args()
    bereich = f"{a.base}...HEAD"
    dateien = [d for d in git("diff", "--name-only", bereich).splitlines() if d]
    log_diff = git("diff", bereich, "--", LOG)
    ok, meldung = pruefe(dateien, log_diff)
    print(meldung)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
