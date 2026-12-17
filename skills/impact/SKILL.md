---
name: impact
description: Check how much a change or concern really affects users. Use only when I type /impact.
disable-model-invocation: true
argument-hint: "[finding, concern, PR number, branch, commit, path, or question]"
---

# Impact

Start the `impact-reviewer` agent to check how much a change or a concern really affects users.
Use it when an agent raises an alarm, for example a review finding, a bug, or a risky change, and you want to know if users would feel it.

1. Find the target from the arguments: `$ARGUMENTS`.
   - The target can be a concern, a finding, a review comment, a bug, a PR, a branch, a commit, or a path.
   - With no arguments, use the latest concern in this conversation.
     When there is none, use the current branch: its commits since the base branch and the changes that are not committed.
     Find the base branch with `git symbolic-ref refs/remotes/origin/HEAD`. Do not assume `main`.
2. Start the `impact-reviewer` agent in the foreground. The agent cannot see this conversation, so its prompt must stand on its own. Give it:
   - The concern in full, with its source, for example the roborev job ID, the review comment, or the agent that raised it.
   - The code that it applies to and the commands that show it, for example `git diff origin/<base>...HEAD` or `gh pr view 46`.
     When there are changes that are not committed, also give it `git status` and `git diff HEAD`.
   - Each claim in this conversation about severity, users, or how the system behaves, labeled as a claim to check, with who stated it.
3. Show me the agent's report without changes. Then add one line with what you would do next, if anything.
   When the report lists next checks that you can run safely, offer to run them.
