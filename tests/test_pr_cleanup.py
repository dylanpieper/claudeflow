import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "hooks" / "pr-cleanup.sh"
BASH = "/bin/bash"

# Stub gh: answers `gh pr view <pr> --json ...` from pr.json next to it.
STUB = """#!/bin/bash
dir=$(dirname "$0")
[[ $1 == pr && $2 == view ]] || exit 2
cat "$dir/pr.json"
"""

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def git(cwd, *args):
    result = subprocess.run(
        ["git", *args], cwd=cwd, env={**os.environ, **GIT_ENV}, capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def commit(cwd, name):
    (Path(cwd) / name).write_text(name)
    git(cwd, "add", name)
    git(cwd, "commit", "-qm", name)


def make_repo(tmp_path, keep_remote=False):
    """A clone on branch `feature`, pushed, then squash-merged into main on the origin.

    With keep_remote, `feature` stays on the origin, as when GitHub does not auto-delete it.
    Returns the clone, the PR head SHA, and a second clone of the origin.
    """
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    work = tmp_path / "work"
    git(tmp_path, "clone", "-q", str(origin), str(work))
    commit(work, "base.txt")
    git(work, "push", "-q", "origin", "main")
    git(work, "switch", "-qc", "feature")
    commit(work, "feature.txt")
    git(work, "push", "-q", "-u", "origin", "feature")
    head = git(work, "rev-parse", "HEAD")

    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(origin), str(other))
    git(other, "merge", "-q", "--squash", "origin/feature")
    git(other, "commit", "-qm", "Squash feature")
    git(other, "push", "-q", "origin", "main")
    if not keep_remote:
        git(other, "push", "-q", "origin", "--delete", "feature")
    return work, head, other


@pytest.fixture
def repo(tmp_path):
    work, head, _ = make_repo(tmp_path)
    return work, head


def remote_branches(cwd):
    return git(cwd, "ls-remote", "--heads", "origin")


def run(tmp_path, cwd, state="MERGED", head=None, fork=False):
    stub = tmp_path / "bin"
    stub.mkdir(exist_ok=True)
    gh = stub / "gh"
    gh.write_text(STUB)
    gh.chmod(0o755)
    pr = {
        "state": state,
        "headRefName": "feature",
        "headRefOid": head or "0" * 40,
        "baseRefName": "main",
        "isCrossRepository": fork,
    }
    (stub / "pr.json").write_text(json.dumps(pr))
    result = subprocess.run(
        [BASH, str(SCRIPT), "7"],
        cwd=cwd,
        env={**os.environ, **GIT_ENV, "PATH": f"{stub}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    return result.returncode, result.stdout + result.stderr


def branches(cwd):
    return git(cwd, "branch", "--format=%(refname:short)").split()


def test_merged_branch_is_cleaned(tmp_path, repo):
    work, head = repo
    code, out = run(tmp_path, work, head=head)
    assert code == 0, out
    assert git(work, "branch", "--show-current") == "main"
    assert "feature" not in branches(work)
    assert (work / "feature.txt").exists()
    assert git(work, "rev-parse", "main") == git(work, "rev-parse", "origin/main")
    assert "worktree" not in out


def test_open_pr_is_left_alone(tmp_path, repo):
    work, head = repo
    code, out = run(tmp_path, work, state="OPEN", head=head)
    assert code != 0
    assert "not merged" in out
    assert "feature" in branches(work)


def test_unpushed_commit_keeps_branch(tmp_path, repo):
    work, head = repo
    commit(work, "local.txt")
    code, out = run(tmp_path, work, head=head)
    assert code != 0
    assert "not on GitHub" in out
    assert "feature" in branches(work)
    assert git(work, "branch", "--show-current") == "feature"


def test_uncommitted_change_keeps_branch(tmp_path, repo):
    work, head = repo
    (work / "feature.txt").write_text("edited")
    code, out = run(tmp_path, work, head=head)
    assert code != 0
    assert "uncommitted" in out
    assert "feature" in branches(work)


def test_worktree_is_removed(tmp_path, repo):
    work, head = repo
    git(work, "switch", "-q", "main")
    tree = tmp_path / "feature-tree"
    git(work, "worktree", "add", "-q", str(tree), "feature")
    code, out = run(tmp_path, work, head=head)
    assert code == 0, out
    assert not tree.exists()
    assert "feature" not in branches(work)
    assert "and its worktree" in out


def test_dirty_worktree_keeps_branch(tmp_path, repo):
    work, head = repo
    git(work, "switch", "-q", "main")
    tree = tmp_path / "feature-tree"
    git(work, "worktree", "add", "-q", str(tree), "feature")
    (tree / "feature.txt").write_text("edited")
    code, out = run(tmp_path, work, head=head)
    assert code != 0
    assert "worktree" in out and "uncommitted" in out
    assert tree.exists()
    assert "feature" in branches(work)


def test_branch_already_gone(tmp_path, repo):
    work, head = repo
    git(work, "switch", "-q", "main")
    git(work, "branch", "-qD", "feature")
    code, out = run(tmp_path, work, head=head)
    assert code == 0, out
    assert git(work, "rev-parse", "main") == git(work, "rev-parse", "origin/main")


def test_origin_branch_is_deleted(tmp_path):
    work, head, _ = make_repo(tmp_path, keep_remote=True)
    code, out = run(tmp_path, work, head=head)
    assert code == 0, out
    assert "refs/heads/feature" not in remote_branches(work)
    assert "deleted origin/feature" in out


def test_newer_origin_commit_keeps_origin_branch(tmp_path):
    work, head, other = make_repo(tmp_path, keep_remote=True)
    git(other, "switch", "-qc", "feature", "origin/feature")
    commit(other, "late.txt")
    git(other, "push", "-q", "origin", "feature")
    code, out = run(tmp_path, work, head=head)
    assert code != 0
    assert "Kept origin/feature" in out and "rejected" in out
    assert "refs/heads/feature" in remote_branches(work)
    assert "feature" not in branches(work)


def test_fork_leaves_origin_alone(tmp_path):
    work, head, _ = make_repo(tmp_path, keep_remote=True)
    code, out = run(tmp_path, work, head=head, fork=True)
    assert code == 0, out
    assert "refs/heads/feature" in remote_branches(work)
    assert "fork" in out
