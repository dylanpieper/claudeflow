#!/bin/bash
# Watches one pull request and prints one line for each new event.
# Run it under the Monitor tool from the PR's repository: pr-watch.sh <pr>
# Lines:
#   copilot-review <review_id>
#   comment <comment_id> <login>
#   approved <login>
#   changes-requested <login>
#   commented <login>           (a human review with body text and no approval or change request)
#   merged | closed | timeout   (the script exits after these)
# Reviews and comments by the authenticated user, and by bots other than Copilot, print nothing.
# A failed gh call is skipped, and the next poll tries again.
# The events already printed are kept in a state file for this folder and PR,
# so a restarted watch prints only new events. The file is removed after merged or closed.
# PR_WATCH_INTERVAL sets the poll interval in seconds (default 15).
# PR_WATCH_MAX sets the time limit of one run in seconds (default 1740).
#   It is under the 30-minute limit of the Monitor tool, so the run ends with a timeout line.
# PR_WATCH_STATE_DIR sets the state folder (default $TMPDIR/pr-watch).

pr=${1:?usage: pr-watch.sh <pr>}
interval=${PR_WATCH_INTERVAL:-15}
max=${PR_WATCH_MAX:-1740}
copilot=copilot-pull-request-reviewer
me=

state_dir=${PR_WATCH_STATE_DIR:-${TMPDIR:-/tmp}/pr-watch}
mkdir -p "$state_dir" 2>/dev/null
state_file="$state_dir/$(pwd -P | tr '/' '_')-$pr"
seen=" "
[[ -f $state_file ]] && seen=" $(tr '\n' ' ' <"$state_file")"

# Prints the line once. Uses $2 as the key, so a repeat of the same event prints nothing.
emit() {
  case $seen in *" $2 "*) return ;; esac
  seen="$seen$2 "
  echo "$2" >>"$state_file" 2>/dev/null
  echo "$1"
}

# Prints the final line and removes the state file.
finish() {
  rm -f "$state_file"
  echo "$1"
  exit 0
}

# Returns 0 for an author to skip: the user, or a bot other than Copilot.
# $1 is the login without [bot], $2 is the REST user type.
skip_author() {
  [[ -n $me && $1 == "$me" ]] && return 0
  [[ $2 == Bot && $1 != "$copilot" ]]
}

while :; do
  # The authenticated user. Their own reviews and replies are not new feedback.
  # A failed lookup is tried again on the next poll.
  [[ -n $me ]] || me=$(gh api user --jq .login 2>/dev/null)

  if view=$(gh pr view "$pr" --json state 2>/dev/null); then
    reviews=$(gh api "repos/{owner}/{repo}/pulls/$pr/reviews" --paginate 2>/dev/null) || reviews='[]'
    while IFS=$'\t' read -r id login type state has_body; do
      [[ -n $id ]] || continue
      login=${login%"[bot]"}
      if skip_author "$login" "$type"; then
        continue
      elif [[ $login == "$copilot" ]]; then
        emit "copilot-review $id" "r:$id"
      elif [[ $state == APPROVED ]]; then
        emit "approved $login" "r:$id"
      elif [[ $state == CHANGES_REQUESTED ]]; then
        emit "changes-requested $login" "r:$id"
      elif [[ $state == COMMENTED && $has_body == true ]]; then
        # A review with no body only wraps inline comments, which print as comment lines.
        emit "commented $login" "r:$id"
      fi
    done < <(jq -r '.[]? | [.id, .user.login, (.user.type // "User"), .state, ((.body // "") | length > 0)] | @tsv' <<<"$reviews")

    # Inline comments on the diff (c:) and comments in the PR conversation (i:).
    for source in c:pulls i:issues; do
      if comments=$(gh api "repos/{owner}/{repo}/${source#*:}/$pr/comments" --paginate 2>/dev/null); then
        while IFS=$'\t' read -r id login type; do
          [[ -n $id ]] || continue
          login=${login%"[bot]"}
          skip_author "$login" "$type" && continue
          emit "comment $id $login" "${source%%:*}:$id"
        done < <(jq -r '.[]? | [.id, .user.login, (.user.type // "User")] | @tsv' <<<"$comments")
      fi
    done

    case $(jq -r '.state' <<<"$view") in
      MERGED) finish merged ;;
      CLOSED) finish closed ;;
    esac
  fi

  if ((SECONDS >= max)); then
    echo timeout
    exit 0
  fi
  sleep "$interval"
done
