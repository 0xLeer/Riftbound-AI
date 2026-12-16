import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_pr_review import pruefe, review_abschnitt  # noqa: E402

CODE = ["riftbound/engine.py"]


def test_ohne_code_kein_review_noetig():
    assert pruefe(["CLAUDE.md"], "")[0]


def test_code_ohne_review_ist_rot():
    ok, meldung = pruefe(CODE, "## Was\nEtwas.\n")
    assert not ok and "## Review" in meldung


def test_leerer_review_ist_rot():
    assert not pruefe(CODE, "## Review\n\n## Messung\n| a |\n")[0]


def test_review_mit_inhalt_ist_gruen():
    body = "## Was\nx\r\n## Review\r\ncode-reviewer: keine Befunde.\r\n\r\n## Messung\n"
    assert pruefe(CODE, body)[0]
    assert review_abschnitt(body) == "code-reviewer: keine Befunde."


def test_unterabschnitt_gehoert_zum_review():
    body = "## Review\n### Befunde\n- engine.py:10 Hinweis\n"
    assert pruefe(["scripts/messung.py"], body)[0]


def test_aehnliche_ueberschrift_zaehlt_nicht():
    assert not pruefe(CODE, "## Reviewer-Notizen\nx\n")[0]
    assert review_abschnitt(None) is None


def test_nur_kommentar_gilt_als_leer():
    assert not pruefe(CODE, "## Review\n<!-- Ergebnis von code-reviewer -->\n")[0]
