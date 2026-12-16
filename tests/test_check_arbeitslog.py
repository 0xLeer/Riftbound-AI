import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_arbeitslog import pruefe  # noqa: E402

NEUER_EINTRAG = "+++ b/reports/arbeitslog.md\n+## 2026-12-17 · PR #48 · Test\n+- **Ziel:** x\n"


def test_nur_doku_braucht_keinen_eintrag():
    ok, _ = pruefe(["CLAUDE.md", "ROADMAP.md"], "")
    assert ok


def test_code_ohne_eintrag_ist_rot():
    ok, meldung = pruefe(["riftbound/engine.py", "README.md"], "")
    assert not ok
    assert "riftbound/engine.py" in meldung


def test_scripts_ohne_eintrag_ist_rot():
    ok, _ = pruefe(["scripts/matchups.py"], "")
    assert not ok


def test_code_mit_neuem_eintrag_ist_gruen():
    ok, _ = pruefe(["riftbound/bots.py", "reports/arbeitslog.md"], NEUER_EINTRAG)
    assert ok


def test_nur_geaenderter_alter_eintrag_reicht_nicht():
    diff = "+++ b/reports/arbeitslog.md\n-- **Offene Fragen:** a\n+- **Offene Fragen:** b\n"
    ok, _ = pruefe(["scripts/meta_radar.py", "reports/arbeitslog.md"], diff)
    assert not ok


def test_aehnlicher_ordnername_zaehlt_nicht():
    ok, _ = pruefe(["riftbound_old/x.py", "tests/scripts/y.py"], "")
    assert ok
