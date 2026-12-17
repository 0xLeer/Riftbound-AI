"""CI-Prüfung: Ändert ein PR Code in riftbound/ oder scripts/, braucht seine Beschreibung
einen Abschnitt "## Review" mit dem Ergebnis des Subagenten code-reviewer (Regel in CLAUDE.md).

Der PR-Text kommt aus der Umgebungsvariable PR_BODY (in der CI aus dem PR-Ereignis).

    PR_BODY="..." python scripts/check_pr_review.py --base origin/main
"""
import argparse
import os
import re
import sys

from check_arbeitslog import braucht_eintrag, git


def review_abschnitt(body):
    """Text des Abschnitts '## Review' (ohne Überschrift) oder None, wenn er fehlt."""
    text = re.sub(r"<!--.*?-->", "", (body or "").replace("\r\n", "\n"), flags=re.S)
    zeilen = text.split("\n")
    for i, zeile in enumerate(zeilen):
        if re.fullmatch(r"##\s+Review\s*", zeile.strip()):
            inhalt = []
            for z in zeilen[i + 1:]:
                if re.match(r"#{1,2}\s", z):
                    break
                inhalt.append(z)
            return "\n".join(inhalt).strip()
    return None


def pruefe(dateien, body):
    """(ok, meldung) für die geänderten Dateien und den PR-Text."""
    code = braucht_eintrag(dateien)
    if not code:
        return True, "Keine Änderung in riftbound/ oder scripts/: kein Review-Abschnitt nötig."
    inhalt = review_abschnitt(body)
    if inhalt is None:
        return False, ("Der PR ändert Code, aber die Beschreibung hat keinen Abschnitt '## Review'. "
                       "Subagent code-reviewer laufen lassen und sein Ergebnis dort eintragen.")
    if not inhalt:
        return False, "Der Abschnitt '## Review' ist leer. Ergebnis von code-reviewer eintragen."
    return True, "Abschnitt '## Review' vorhanden."


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="origin/main", help="Vergleichsstand (Basis des PRs)")
    a = ap.parse_args()
    dateien = [d for d in git("diff", "--name-only", f"{a.base}...HEAD").splitlines() if d]
    ok, meldung = pruefe(dateien, os.environ.get("PR_BODY", ""))
    print(meldung)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
