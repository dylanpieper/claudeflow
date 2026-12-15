#!/bin/bash
# Cleans up after a merged pull request: pr-cleanup.sh <pr>
# Run it from the PR's repository after pr-watch.sh prints `merged`.
# Steps: prune, remove the PR branch's worktree, switch to the base branch,
# fast-forward it, and delete the local PR branch.
# It deletes the branch only when all of these are true, so it needs no approval prompt:
#   - GitHub reports the PR as MERGED.
#   - The local branch has no commits that are not in the PR on GitHub.
#   - The worktree and the current checkout have no uncommitted changes.
# Otherwise it stops, changes nothing more, and says why (exit 1).

set -u
pr=${1:?usage: pr-cleanup.sh <pr>}

stop() {
  echo "pr-cleanup: $1" >&2
  exit 1
}

command -v jq >/dev/null || stop "jq is not on PATH."
info=$(gh pr view "$pr" --json state,headRefName,headRefOid,baseRefName 2>/dev/null) || stop "cannot read PR $pr with gh."
state=$(jq -r .state <<<"$info")
branch=$(jq -r .headRefName <<<"$info")
head=$(jq -r .headRefOid <<<"$info")
base=$(jq -r .baseRefName <<<"$info")
[[ $state == MERGED ]] || stop "PR $pr is $state, not merged. Nothing changed."

git fetch -q --prune origin || stop "git fetch failed."
removed_tree=

if git show-ref -q --verify "refs/heads/$branch"; then
  tip=$(git rev-parse "refs/heads/$branch")
  if [[ $tip != "$head" ]]; then
    git cat-file -e "$head^{commit}" 2>/dev/null && git merge-base --is-ancestor "$tip" "$head" ||
      stop "branch $branch has commits that are not on GitHub in PR $pr. Kept it."
  fi

  # The worktree that has the branch checked out, if it is not this checkout.
  here=$(git rev-parse --show-toplevel)
  tree=$(git worktree list --porcelain | awk -v b="branch refs/heads/$branch" '
    /^worktree / { path = substr($0, 10) }
    $0 == b { print path }')
  if [[ -n $tree && $tree != "$here" ]]; then
    git worktree remove "$tree" || stop "worktree $tree has uncommitted changes. Kept it and the branch."
    removed_tree=" and its worktree"
  fi
fi

[[ -z $(git status --porcelain) ]] || stop "this checkout has uncommitted changes. Kept branch $branch."
if [[ $(git branch --show-current) != "$base" ]]; then
  git switch -q "$base" || stop "cannot switch to $base."
fi
git pull -q --ff-only origin "$base" || stop "cannot fast-forward $base."

if git show-ref -q --verify "refs/heads/$branch"; then
  git branch -q -D "$branch" || stop "cannot delete $branch."
  echo "pr-cleanup: PR $pr merged. Removed $branch$removed_tree, and $base is at $(git rev-parse --short HEAD)."
else
  echo "pr-cleanup: PR $pr merged. $branch was already gone, and $base is at $(git rev-parse --short HEAD)."
fi
