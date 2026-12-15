import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "hooks" / "pr-watch-hook.sh"
BASH = "/bin/bash"

# Stub gh: logs each call, and answers `pr view` and `api .../rules/branches/...` from fixtures.
# A fixture that says FAIL makes the call exit 1.
STUB = """#!/bin/bash
dir=$(dirname "$0")
echo "$*" >> "$dir/calls.log"
if [[ $1 == pr && $2 == view ]]; then f=view
elif [[ $1 == api && $2 == *"/rules/branches/"* ]]; then f=rules
else exit 2; fi
grep -qx FAIL "$dir/$f.json" && exit 1
cat "$dir/$f.json"
"""

COPILOT_RULES = [{"type": "pull_request"}, {"type": "copilot_code_review", "parameters": {}}]
PR = {"number": 12, "url": "https://github.com/o/r/pull/12", "isDraft": False, "baseRefName": "main"}


def run(tmp_path, command, pr=PR, rules=COPILOT_RULES):
    stub = tmp_path / "bin"
    stub.mkdir()
    gh = stub / "gh"
    gh.write_text(STUB)
    gh.chmod(0o755)
    for name, data in (("view", pr), ("rules", rules)):
        (stub / f"{name}.json").write_text("FAIL\n" if data is None else json.dumps(data))
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"stdout": "", "stderr": ""},
        "cwd": str(tmp_path),
    }
    result = subprocess.run(
        [BASH, str(SCRIPT)],
        input=json.dumps(payload),
        env={**os.environ, "PATH": f"{stub}:{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0
    log = stub / "calls.log"
    calls = log.read_text().splitlines() if log.exists() else []
    return result.stdout.strip(), calls


def context(out):
    data = json.loads(out)["hookSpecificOutput"]
    assert data["hookEventName"] == "PostToolUse"
    return data["additionalContext"]


def test_create_with_copilot_rule_emits_context(tmp_path):
    out, calls = run(tmp_path, "gh pr create --fill")
    text = context(out)
    assert "pr-watch.sh 12" in text
    assert "rules/pr-watch.md" in text
    assert "https://github.com/o/r/pull/12" in text
    assert "Copilot code review is on" in text
    assert any("rules/branches/main" in c for c in calls)


def test_ready_with_number(tmp_path):
    out, calls = run(tmp_path, "gh pr ready 12")
    assert out
    assert calls[0].startswith("pr view 12 ")


def test_create_after_push(tmp_path):
    out, _ = run(tmp_path, "git push -u origin HEAD && gh pr create --title t --body b")
    assert out


def test_draft_silent(tmp_path):
    out, _ = run(tmp_path, "gh pr create --draft --fill", pr={**PR, "isDraft": True})
    assert out == ""


def test_ready_undo_silent(tmp_path):
    out, _ = run(tmp_path, "gh pr ready 12 --undo", pr={**PR, "isDraft": True})
    assert out == ""


def test_no_copilot_rule_still_watches(tmp_path):
    out, _ = run(tmp_path, "gh pr create --fill", rules=[])
    text = context(out)
    assert "pr-watch.sh 12" in text
    assert "Copilot code review is off" in text


def test_rules_404_still_watches(tmp_path):
    out, _ = run(tmp_path, "gh pr create --fill", rules=None)
    text = context(out)
    assert "pr-watch.sh 12" in text
    assert "Copilot code review is off" in text


def test_no_pr_silent(tmp_path):
    out, _ = run(tmp_path, "gh pr create --fill", pr=None)
    assert out == ""


@pytest.mark.parametrize("command", ["gh pr list", "git push", "gh pr view 12", "ls"])
def test_other_commands_silent(tmp_path, command):
    out, calls = run(tmp_path, command)
    assert out == ""
    assert calls == []


def test_quoted_text_silent(tmp_path):
    out, calls = run(tmp_path, "echo 'gh pr create'")
    assert out == ""
    assert calls == []
