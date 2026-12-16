"""Tests für die Merge-Sperre (.claude/hooks/merge_sperre.py): Merges macht nur Kemal."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "merge_sperre.py"
MELDUNG = "Merges macht nur Kemal – melde stattdessen, dass der PR bereit ist."


@pytest.fixture
def repo(tmp_path):
    """Leeres Git-Repo mit den Zweigen main und feature, feature ausgecheckt."""
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "start")
    git("checkout", "-q", "-b", "feature")
    return tmp_path, git


def lauf(tool, cwd=None, **inp):
    ev = json.dumps({"tool_name": tool, "tool_input": inp, "cwd": str(cwd or "")})
    return subprocess.run([sys.executable, str(HOOK)], input=ev, text=True, capture_output=True)


@pytest.mark.parametrize("cmd", [
    "gh pr merge 3 --squash",
    "gh -R 0xLeer/Riftbound-AI pr merge 3 --auto",
    "gh api -X PUT repos/0xLeer/Riftbound-AI/pulls/3/merge",
    "gh api -X PUT repos/0xLeer/Riftbound-AI/pulls/3/ccr/auto_merge -f merge_method=squash",
    "gh api -X POST repos/0xLeer/Riftbound-AI/merges -f base=main -f head=x",
    "gh api graphql -f query='mutation { mergePullRequest(input:{}) { clientMutationId } }'",
    "curl -X PUT https://api.github.com/repos/0xLeer/Riftbound-AI/pulls/3/merge",
    "git push origin main",
    "git push origin HEAD:main",
    "git push -f origin feature:refs/heads/main",
    "git push --all origin",
    "git checkout main && git merge feature",
    "git switch main; git pull origin feature",
])
def test_blockiert_merges(cmd, repo):
    r = lauf("Bash", cwd=repo[0], command=cmd)
    assert r.returncode == 2, cmd
    assert MELDUNG in r.stderr


def test_blockiert_auf_main(repo):
    pfad, git = repo
    git("checkout", "-q", "main")
    assert lauf("Bash", cwd=pfad, command="git merge feature").returncode == 2
    assert lauf("Bash", cwd=pfad, command="git push").returncode == 2
    assert lauf("Bash", cwd=pfad, command="git push -u origin").returncode == 2


@pytest.mark.parametrize("cmd", [
    "git push -u origin claude/project-thread-n7cduz",
    "git push",
    "git merge --no-edit FETCH_HEAD",
    "git fetch origin main",
    "git checkout -b neu main",
    "git log main..feature",
    "gh api repos/0xLeer/Riftbound-AI/pulls -f title=x -f head=y -f base=main",
    "gh api repos/0xLeer/Riftbound-AI/pulls/3",
    "grep -rn merge .claude/",
    "python -m pytest -q",
])
def test_erlaubt_arbeit_auf_eigenem_zweig(cmd, repo):
    assert lauf("Bash", cwd=repo[0], command=cmd).returncode == 0, cmd


def test_blockiert_github_werkzeuge():
    r = lauf("mcp__github__merge_pull_request", owner="0xLeer", repo="Riftbound-AI", pull_number=3)
    assert r.returncode == 2 and MELDUNG in r.stderr
    assert lauf("mcp__remote-devices__github__merge_pull_request", pull_number=3).returncode == 2
    assert lauf("mcp__github__enable_pr_auto_merge", pull_number=3).returncode == 2
    assert lauf("mcp__github__create_pull_request", title="x").returncode == 0
    assert lauf("mcp__github__update_pull_request_branch", pull_number=3).returncode == 0


def test_folgt_verzeichniswechsel(repo, tmp_path_factory):
    pfad, git = repo
    git("checkout", "-q", "main")
    anderswo = tmp_path_factory.mktemp("anderswo")
    assert lauf("Bash", cwd=anderswo, command=f"cd {pfad} && git merge feature").returncode == 2
    assert lauf("Bash", cwd=anderswo, command=f"git -C {pfad} merge feature").returncode == 2


def test_repo_ohne_commits_auf_main(tmp_path):
    """Frisches Repo (noch kein Commit): main muss trotzdem erkannt werden."""
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    assert lauf("Bash", cwd=tmp_path, command="git merge x").returncode == 2
    assert lauf("Bash", cwd=tmp_path, command="git push").returncode == 2


@pytest.mark.parametrize("cmd", [
    "git fetch origin main && git merge --no-edit FETCH_HEAD",
    "git pull origin main",
    "git merge-base HEAD origin/main",
])
def test_main_in_feature_branch_holen_erlaubt(cmd, repo):
    assert lauf("Bash", cwd=repo[0], command=cmd).returncode == 0
