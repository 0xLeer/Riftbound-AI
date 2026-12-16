"""Tests für die Merge-Sperre (.claude/hooks/merge_sperre.py): Merges macht nur Kemal."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "merge_sperre.py"


@pytest.fixture(scope="module")
def repos(tmp_path_factory):
    """Zwei Wegwerf-Repos: eins steht auf main, eins auf einem Feature-Branch."""
    out = {}
    for name in ("main", "feature"):
        d = tmp_path_factory.mktemp(name)
        subprocess.run(["git", "init", "-q", "-b", "main", str(d)], check=True)
        if name == "feature":
            subprocess.run(["git", "-C", str(d), "checkout", "-q", "-b", "claude/x"], check=True)
        out[name] = str(d)
    return out


def lauf(tool, cwd=".", **inp):
    ev = json.dumps({"tool_name": tool, "tool_input": inp, "cwd": cwd})
    return subprocess.run([sys.executable, str(HOOK)], input=ev, text=True, capture_output=True)


@pytest.mark.parametrize("cmd", [
    "gh pr merge 21 --squash",
    "gh api -X PUT repos/0xLeer/Riftbound-AI/pulls/21/merge",
    "gh api -X PUT repos/0xLeer/Riftbound-AI/pulls/21/ccr/auto_merge -f merge_method=squash",
    "gh api repos/0xLeer/Riftbound-AI/merges -f base=main -f head=claude/x",
    "git push origin main",
    "git push -u origin HEAD:main",
    "git push origin claude/x:refs/heads/main",
    "git checkout main && git merge claude/x",
])
def test_blockiert_ueberall(repos, cmd):
    r = lauf("Bash", repos["feature"], command=cmd)
    assert r.returncode == 2
    assert "Merges macht nur Kemal" in r.stderr


@pytest.mark.parametrize("cmd", ["git merge claude/x", "git pull", "git push"])
def test_blockiert_auf_main(repos, cmd):
    assert lauf("Bash", repos["main"], command=cmd).returncode == 2


@pytest.mark.parametrize("cmd", [
    "git push -u origin claude/project-thread-bc8sln",
    "git fetch origin main && git merge --no-edit FETCH_HEAD",
    "git pull origin main",
    "git merge-base HEAD origin/main",
    "gh api repos/0xLeer/Riftbound-AI/pulls/21",
    "python -m pytest -q",
])
def test_erlaubt_auf_feature_branch(repos, cmd):
    assert lauf("Bash", repos["feature"], command=cmd).returncode == 0


def test_mcp_werkzeuge():
    assert lauf("mcp__github__merge_pull_request", pullNumber=21).returncode == 2
    assert lauf("mcp__remote-devices__github__merge_pull_request", pull_number=21).returncode == 2
    assert lauf("mcp__github__update_pull_request_branch", pullNumber=21).returncode == 0
    assert lauf("mcp__github__get_pull_request", pullNumber=21).returncode == 0
