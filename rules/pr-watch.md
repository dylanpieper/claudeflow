# PR watch

After Claude opens a pull request for review, `hooks/pr-watch-hook.sh` tells Claude to watch it.
The hook also says whether the base branch rules include Copilot code review.

- Watch every PR that is open for review, also when Copilot review is off.
  With no Copilot review, it is usually a personal project that I merge soon.
  The watch then exists mainly to clean up after the merge.
- Start the Monitor tool on `$HOME/.claude/hooks/pr-watch.sh <pr>` from the PR's repository,
  with `timeout_ms` set to 1800000.
- The watcher polls every 15 seconds. Each run stops after 29 minutes with a `timeout` line,
  before the 30-minute limit of the Monitor tool.
  It prints one line for each new event.
  A restarted run in the same folder prints only events that it did not print before.
  It skips your own reviews and replies, and bots other than Copilot.
- Handle all lines from one poll together.
  A Copilot review prints `copilot-review` and one `comment` line for each point,
  so handle each point once and keep a record of the comment IDs that you handled.

## React to each line

- `copilot-review <id>`, `comment <id> <login>`, `commented <login>`, or `changes-requested <login>`:
  - Read the new feedback with `gh pr view <pr> --comments` and `gh api repos/{owner}/{repo}/pulls/<pr>/comments`.
  - Handle each point like a roborev finding (see `rules/roborev.md`):
    prove it, then explain the fix and wait for my OK, or skip or disprove it with the reason.
  - Put each fix in a new commit, because the PR branch is pushed.
  - After you push, reply on each thread with what you fixed, skipped, or disproved, and the SHA.
    Do not resolve a thread that a human started.
- `approved <login>`: tell me. Do not merge. I approve each merge.
- `merged`: run `$HOME/.claude/hooks/pr-cleanup.sh <pr>` from the same folder, and tell me its last line.
  - It prunes, removes the PR branch's worktree, switches to the base branch, fast-forwards it, and deletes the local branch.
    Then it deletes the PR branch on `origin`.
  - It deletes the local branch only when GitHub reports the PR as merged and the branch has no commits that are not in the PR.
  - It deletes the branch on `origin` only when the PR is not from a fork and the branch tip is still the PR head.
  - When it stops (exit 1), tell me why and change nothing yourself.
- `closed`: tell me. Delete nothing.
- `timeout`: start the watch again from the same folder, with no message to me.
  After 24 hours of watching, stop and tell me.

Copilot leaves only `COMMENTED` reviews. It never approves a PR.
The watch stops when the session ends.
