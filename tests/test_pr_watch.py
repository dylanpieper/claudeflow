import json
import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "hooks" / "pr-watch.sh"
BASH = "/bin/bash"

# Stub gh: each call of a kind ("user", "view", "reviews", "comments", or "issue") reads the next fixture.
# The last fixture repeats. A fixture of None makes that call exit 1.
STUB = """#!/bin/bash
dir=$(dirname "$0")
if [[ $1 == api && $2 == user ]]; then kind=user
elif [[ $1 == pr && $2 == view ]]; then kind=view
elif [[ $1 == api && $2 == *"/pulls/"*"/reviews"* ]]; then kind=reviews
elif [[ $1 == api && $2 == *"/issues/"* ]]; then kind=issue
elif [[ $1 == api && $2 == *"/pulls/"*"/comments"* ]]; then kind=comments
else exit 2; fi
n=$(cat "$dir/$kind.count" 2>/dev/null || echo 0)
echo $((n + 1)) > "$dir/$kind.count"
last=$(ls "$dir" | grep -c "^$kind\\.[0-9]*\\.json$")
i=$(( n < last ? n : last - 1 ))
f="$dir/$kind.$i.json"
grep -qx FAIL "$f" && exit 1
cat "$f"
"""


def user(login):
    return {"login": login, "type": "Bot" if login.endswith("[bot]") else "User"}


def review(rid, login, state="COMMENTED", body=""):
    return {"id": rid, "user": user(login), "state": state, "body": body}


# One poll: the PR state from `gh pr view` and the reviews from the REST endpoint.
def view(state="OPEN", reviews=()):
    return {"state": state, "reviews": list(reviews)}


def comment(cid, login):
    return {"id": cid, "user": user(login)}


def run(tmp_path, views, comments=([],), issue=([],), me=("me",), interval="0", max_s="30"):
    # Each run gets its own stub folder, so a test can restart the watcher with new fixtures.
    stub = tmp_path / f"bin{len(list(tmp_path.glob('bin*')))}"
    stub.mkdir()
    gh = stub / "gh"
    gh.write_text(STUB)
    gh.chmod(0o755)
    states = [None if v is None else {"state": v["state"]} for v in views]
    reviews = [[] if v is None else v["reviews"] for v in views]
    fixtures = (
        ("view", states),
        ("reviews", reviews),
        ("comments", comments),
        ("issue", issue),
        ("user", me),
    )
    for kind, items in fixtures:
        for i, item in enumerate(items):
            if item is None:
                text = "FAIL\n"
            elif kind == "user":
                text = f"{item}\n"
            else:
                text = json.dumps(item)
            (stub / f"{kind}.{i}.json").write_text(text)
    env = {
        **os.environ,
        "PATH": f"{stub}:{os.environ['PATH']}",
        "PR_WATCH_INTERVAL": interval,
        "PR_WATCH_MAX": max_s,
        "PR_WATCH_STATE_DIR": str(tmp_path / "state"),
    }
    result = subprocess.run(
        [BASH, str(SCRIPT), "12"],
        env=env,
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=20,
    )
    return result.returncode, result.stdout.splitlines()


def state_files(tmp_path):
    return list((tmp_path / "state").glob("*")) if (tmp_path / "state").exists() else []


def test_restart_prints_only_new_events(tmp_path):
    old = review(70, "copilot-pull-request-reviewer[bot]")
    _, first = run(tmp_path, [view(reviews=[old])], comments=[[comment(71, "alice")]], max_s="0")
    assert first == ["copilot-review 70", "comment 71 alice", "timeout"]
    new = comment(72, "alice")
    _, second = run(
        tmp_path,
        [view(reviews=[old]), view("MERGED", [old])],
        comments=[[comment(71, "alice"), new]],
    )
    assert second == ["comment 72 alice", "merged"]


def test_state_removed_after_merge(tmp_path):
    run(tmp_path, [view(reviews=[review(80, "alice", "APPROVED")])], max_s="0")
    assert state_files(tmp_path)
    run(tmp_path, [view("MERGED")])
    assert state_files(tmp_path) == []


def test_default_interval_is_15_seconds():
    assert 'interval=${PR_WATCH_INTERVAL:-15}' in SCRIPT.read_text()


def test_copilot_review_printed_once(tmp_path):
    r = review(5, "copilot-pull-request-reviewer[bot]")
    code, lines = run(tmp_path, [view(reviews=[r]), view(reviews=[r]), view("MERGED", [r])])
    assert code == 0
    assert lines.count("copilot-review 5") == 1
    assert lines[-1] == "merged"


def test_human_approval_and_changes(tmp_path):
    reviews = [review("PRR_1", "alice", "APPROVED"), review("PRR_2", "bob", "CHANGES_REQUESTED")]
    _, lines = run(tmp_path, [view(reviews=reviews), view("MERGED", reviews)])
    assert "approved alice" in lines
    assert "changes-requested bob" in lines
    assert lines.count("approved alice") == 1


def test_comment_events(tmp_path):
    comments = [comment(9, "copilot-pull-request-reviewer[bot]"), comment(10, "alice")]
    _, lines = run(tmp_path, [view(), view(), view("MERGED")], [comments])
    assert lines.count("comment 9 copilot-pull-request-reviewer") == 1
    assert lines.count("comment 10 alice") == 1


def test_merged_at_first_poll(tmp_path):
    code, lines = run(tmp_path, [view("MERGED")])
    assert code == 0
    assert lines == ["merged"]


def test_closed(tmp_path):
    code, lines = run(tmp_path, [view("CLOSED")])
    assert code == 0
    assert lines[-1] == "closed"


def test_timeout(tmp_path):
    code, lines = run(tmp_path, [view()], max_s="0")
    assert code == 0
    assert lines[-1] == "timeout"


def test_gh_error_keeps_polling(tmp_path):
    code, lines = run(tmp_path, [None, view("MERGED")])
    assert code == 0
    assert lines[-1] == "merged"


def test_conversation_comment(tmp_path):
    _, lines = run(tmp_path, [view(), view("MERGED")], issue=[[comment(20, "carol")]])
    assert lines.count("comment 20 carol") == 1


def test_human_comment_review(tmp_path):
    reviews = [review("PRR_3", "dana", "COMMENTED", body="Please rename this.")]
    _, lines = run(tmp_path, [view(reviews=reviews), view("MERGED", reviews)])
    assert lines.count("commented dana") == 1


def test_comment_review_without_body_silent(tmp_path):
    reviews = [review("PRR_4", "dana", "COMMENTED")]
    _, lines = run(tmp_path, [view(reviews=reviews), view("MERGED", reviews)])
    assert lines == ["merged"]


def test_own_reviews_and_comments_skipped(tmp_path):
    reviews = [review("PRR_6", "me", "COMMENTED", body="Fixed in abc123.")]
    _, lines = run(
        tmp_path,
        [view(reviews=reviews), view("MERGED", reviews)],
        comments=[[comment(30, "me")]],
        issue=[[comment(31, "me")]],
    )
    assert lines == ["merged"]


def test_bot_comments_skipped_except_copilot(tmp_path):
    _, lines = run(
        tmp_path,
        [view(), view("MERGED")],
        comments=[[comment(40, "copilot-pull-request-reviewer[bot]")]],
        issue=[[comment(41, "codecov[bot]"), comment(42, "github-actions[bot]")]],
    )
    assert lines == ["comment 40 copilot-pull-request-reviewer", "merged"]


def test_bot_reviews_skipped_except_copilot(tmp_path):
    reviews = [
        review(50, "lint-bot[bot]", "CHANGES_REQUESTED"),
        review(51, "lint-bot[bot]", "COMMENTED", body="3 issues"),
        review(52, "copilot-pull-request-reviewer[bot]"),
    ]
    _, lines = run(tmp_path, [view(reviews=reviews), view("MERGED", reviews)])
    assert lines == ["copilot-review 52", "merged"]


def test_own_login_retried_after_failure(tmp_path):
    _, lines = run(
        tmp_path,
        [view(), view(), view("MERGED")],
        issue=[[], [comment(60, "me")]],
        me=(None, "me"),
    )
    assert lines == ["merged"]
