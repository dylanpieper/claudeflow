# Prints yes when a PR can merge with no prompt: an approval of the head commit and no change request.
# Input: gh pr view --json reviewDecision,latestReviews,headRefOid. gh-pr-guard.sh and its tests read this file.
.headRefOid as $head
| (.latestReviews // []) as $reviews
| if (.reviewDecision == "APPROVED" or (.reviewDecision // "") == "")
    and any($reviews[]; .state == "APPROVED" and .commit.oid == $head)
    and all($reviews[]; .state != "CHANGES_REQUESTED")
  then "yes"
  else "no"
  end
