#!/bin/bash
# Cleans up after a merged pull request: pr-cleanup.sh <pr>
# Run it from the PR's repository after pr-watch.sh prints `merged`.
# Steps: prune, remove the PR branch's worktree, switch to the base branch,
# fast-forward it, delete the local PR branch, and delete the PR branch on origin.
# It moves .superpowers/<branch>/ of the worktree (before its removal) and of the current checkout to the Trash.
# It deletes the branches only when all of these are true, so it needs no approval prompt:
#   - GitHub reports the PR as MERGED.
#   - The local branch has no commits that are not in the PR on GitHub.
#   - The worktree and the current checkout have no uncommitted changes.
#   - For the branch on origin: the PR is not from a fork, and the branch tip is still the PR head.
# Otherwise it stops, changes nothing more, and says why (exit 1).

set -u
pr=${1:?usage: pr-cleanup.sh <pr>}

stop() {
  echo "pr-cleanup: $1" >&2
  exit 1
}

command -v jq >/dev/null || stop "jq is not on PATH."
info=$(gh pr view "$pr" --json state,headRefName,headRefOid,baseRefName,isCrossRepository 2>/dev/null) || stop "cannot read PR $pr with gh."
state=$(jq -r .state <<<"$info")
branch=$(jq -r .headRefName <<<"$info")
head=$(jq -r .headRefOid <<<"$info")
base=$(jq -r .baseRefName <<<"$info")
fork=$(jq -r .isCrossRepository <<<"$info")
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
    [[ -z $(git -C "$tree" status --porcelain) ]] ||
      stop "worktree $tree has uncommitted changes. Kept it and the branch."
    # git worktree remove deletes ignored files, so move the branch's plans to the Trash first.
    tree_sp="$tree/.superpowers/$branch"
    if [[ $branch != *..* && -d $tree_sp ]]; then
      trash "$tree_sp" 2>/dev/null || stop "trash failed for $tree_sp. Kept the worktree and branch $branch."
    fi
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
  local_msg="Removed $branch$removed_tree"
else
  local_msg="$branch was already gone locally"
fi

# The merged branch's local plans and specs. Git ref names cannot contain `..`, so this is only a guard.
sp_dir="$(git rev-parse --show-toplevel)/.superpowers/$branch"
if [[ $branch != *..* && -d $sp_dir ]]; then
  if trash "$sp_dir" 2>/dev/null; then
    local_msg+=", trashed .superpowers/$branch"
  else
    local_msg+=", kept .superpowers/$branch: trash failed"
  fi
fi

# The lease deletes the branch on origin only if its tip is still the PR head.
if [[ $fork == true ]]; then
  remote_msg="the branch is on a fork, so origin is unchanged"
elif ! git show-ref -q --verify "refs/remotes/origin/$branch"; then
  remote_msg="origin/$branch was already gone"
elif push_err=$(git push -q --force-with-lease="refs/heads/$branch:$head" origin --delete "$branch" 2>&1); then
  remote_msg="deleted origin/$branch"
else
  stop "PR $pr merged. $local_msg, and $base is at $(git rev-parse --short HEAD). Kept origin/$branch: $(grep -m 1 -E '^( ! |fatal:|error:)' <<<"$push_err" | sed 's/^ *//')"
fi
echo "pr-cleanup: PR $pr merged. $local_msg, $remote_msg, and $base is at $(git rev-parse --short HEAD)."
