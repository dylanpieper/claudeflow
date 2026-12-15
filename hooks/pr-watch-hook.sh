#!/bin/bash
# PostToolUse hook for Bash.
# After `gh pr create`, `gh pr new`, or `gh pr ready`, checks whether the PR is open for review.
# If it is, tells Claude to watch the PR with pr-watch.sh and to follow rules/pr-watch.md,
# and says whether the base branch rules include Copilot code review.
# For a draft PR, and on any error before the rules lookup, prints nothing.
# Limits: reads the command text only. A segment counts only when gh is its first word,
# after any leading env or VAR=value words. A path to gh also counts.

input=$(</dev/stdin)
command -v jq >/dev/null || exit 0
command -v gh >/dev/null || exit 0
command=$(jq -r '.tool_input.command // empty' <<<"$input")
cwd=$(jq -r '.cwd // empty' <<<"$input")
[[ $command == *gh* ]] || exit 0

# Prints one segment per line. Splits on ; & | and newlines outside quotes.
split_command() {
  LC_ALL=C awk '{
    out = ""; q = ""; n = length($0)
    for (i = 1; i <= n; i++) {
      c = substr($0, i, 1)
      if (q != "") {
        if (q == "\"" && c == "\\") { out = out c substr($0, i + 1, 1); i++; continue }
        if (c == q) q = ""
        out = out c; continue
      }
      if (c == "\047" || c == "\"") { q = c; out = out c }
      else if (c == "\\") { out = out c substr($0, i + 1, 1); i++ }
      else if (c == ";" || c == "&" || c == "|") { print out; out = "" }
      else out = out c
    }
    print out
  }' <<<"$1"
}

# Sets PR_ARG and returns 0 when the segment runs gh pr create, new, or ready.
# PR_ARG is the PR that `ready` names, or empty for the current branch.
match_segment() {
  local -a t
  read -ra t <<<"$1"
  local i=0 n=${#t[@]}
  while ((i < n)) && [[ ${t[i]} == env || ${t[i]} == [A-Za-z_]*=* ]]; do ((i++)); done
  [[ ${t[i]##*/} == gh && ${t[i + 1]} == pr ]] || return 1
  PR_ARG=
  case ${t[i + 2]} in
    create | new) return 0 ;;
    ready)
      local w
      for w in "${t[@]:i+3}"; do
        [[ $w == -* ]] && continue
        PR_ARG=${w//[\"\']/}
        break
      done
      return 0
      ;;
  esac
  return 1
}

command=${command//$'\\\n'/ }
found=0
while IFS= read -r segment; do
  if match_segment "$segment"; then
    found=1
    break
  fi
done < <(split_command "$command")
((found)) || exit 0

[[ -n $cwd ]] && { cd "$cwd" || exit 0; }

if [[ -n $PR_ARG ]]; then
  pr=$(gh pr view "$PR_ARG" --json number,url,isDraft,baseRefName 2>/dev/null) || exit 0
else
  pr=$(gh pr view --json number,url,isDraft,baseRefName 2>/dev/null) || exit 0
fi
[[ $(jq -r '.isDraft' <<<"$pr") == false ]] || exit 0
number=$(jq -r '.number' <<<"$pr")
url=$(jq -r '.url' <<<"$pr")
base=$(jq -r '.baseRefName' <<<"$pr")

# A failed rules lookup counts as no Copilot review. The watch still starts.
if rules=$(gh api "repos/{owner}/{repo}/rules/branches/$base" 2>/dev/null) &&
  jq -e 'any(.[]?; .type == "copilot_code_review")' <<<"$rules" >/dev/null; then
  copilot="Copilot code review is on, so expect a Copilot review."
else
  copilot="Copilot code review is off, so the user will likely merge soon. Watch for the merge, then clean up."
fi

context="PR #$number ($url) is open for review. $copilot \
Start the Monitor tool on \`\$HOME/.claude/hooks/pr-watch.sh $number\` from this repository, \
and react to each line as ~/.claude/rules/pr-watch.md says."
jq -n --arg c "$context" '{hookSpecificOutput: {hookEventName: "PostToolUse", additionalContext: $c}}'
exit 0
