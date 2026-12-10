---
name: why
description: Ask 5 whys about the reasoning behind a change. Use only when I type /why.
disable-model-invocation: true
argument-hint: "[PR number, branch, commit, path, or question]"
---

# Why

Start the `why-reviewer` agent to ask 5 whys about the reasoning behind a change.

1. Find the target from the arguments: `$ARGUMENTS`.
   - With no arguments, use the current branch: its commits since the base branch and the changes that are not committed.
     Find the base branch with `git symbolic-ref refs/remotes/origin/HEAD`. Do not assume `main`.
   - A question in the arguments sets the focus of the review.
2. Start the `why-reviewer` agent in the foreground. The agent cannot see this conversation, so its prompt must stand on its own. Give it:
   - The target and the commands that show it, for example `git diff origin/<base>...HEAD` or `gh pr view 46`.
     When there are changes that are not committed, also give it `git status` and `git diff HEAD`.
   - Each reason for the change that this conversation gives, labeled as a claim to check, with who stated it.
   - The decisions that the conversation made, and the options that it rejected.
3. Show me the agent's report without changes. Then add one line with what you would do next, if anything.
