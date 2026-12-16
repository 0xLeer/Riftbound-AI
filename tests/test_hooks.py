"""Tests für den Daten-Schutz-Hook (.claude/hooks/daten_schutz.py)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "daten_schutz.py"


def exitcode(tool, **inp):
    ev = json.dumps({"tool_name": tool, "tool_input": inp})
    return subprocess.run([sys.executable, str(HOOK)], input=ev, text=True, capture_output=True).returncode


@pytest.mark.parametrize("cmd", [
    "rm data/history/winrate_2026-12-15_74fe7ad1.json",
    "rm -rf data/history",
    "mv data/meta_rows.json /tmp/x",
    "echo {} > data/winrate_matrix.json",
    "cat x | tee data/meta_top3.json",
    "sed -i s/a/b/ data/meta_decks.json",
    "cp /tmp/x.json data/meta_field.json",
    "git rm data/history/a.json",
])
def test_blockiert_zerstoerende_befehle(cmd):
    assert exitcode("Bash", command=cmd) == 2


@pytest.mark.parametrize("cmd", [
    "python scripts/import_meta.py",
    "python scripts/meta_radar.py --legend Sett",
    "ls data/history/",
    "grep Sett data/meta_decks.json",
    "cp data/history/a.json /tmp/a.json",
    "python -m pytest -q",
])
def test_erlaubt_lesen_und_skripte(cmd):
    assert exitcode("Bash", command=cmd) == 0


def test_blockiert_schreibwerkzeuge():
    assert exitcode("Write", file_path="/repo/data/history/neu.json") == 2
    assert exitcode("Edit", file_path="C:\\riftbound-ai\\data\\winrate_matrix.json") == 2
    assert exitcode("Edit", file_path="/repo/data/extra-cards.json") == 0
    assert exitcode("Edit", file_path="/repo/riftbound/engine.py") == 0
