#!/bin/bash
# Deploy the FAshion site to Vercel ONCE, only when Kuoyi asks (release page / JKP rebuild / "deploy").
# vercel.json normally has git.deploymentEnabled=false, so pushes to main create NO Vercel deployment.
# This script merges two tiny PRs to main (git push of a claude/* branch + GitHub API):
#   1. vercel.json -> deploymentEnabled {"main": true, "claude/*": false}
#      (main deploys this merge commit; the toggle branch itself makes no preview copy)
#   2. vercel.json -> deploymentEnabled false  (back to no deploys; this push creates none)
# Verified 2027-01-01 (PRs #1401/#1402). Branch must be claude/* (the proxy refuses other new refs).
# Usage (from the repo checkout): bash tools/vercel_deploy_now.sh ["reason"]
set -euo pipefail
R=kuoyichen/FAoutput
WHY="${1:-requested deploy}"
cd "$(git rev-parse --show-toplevel)"
START=$(git rev-parse --abbrev-ref HEAD)
flip() {   # $1 = on|off
  local br="claude/vercel-$1-$(date +%s)" n sha
  git fetch -q origin main
  git checkout -q -B "$br" FETCH_HEAD
  if [ "$1" = on ]; then
    printf '{\n  "git": {\n    "deploymentEnabled": { "main": true, "claude/*": false }\n  }\n}\n' > vercel.json
  else
    printf '{\n  "git": {\n    "deploymentEnabled": false\n  }\n}\n' > vercel.json
  fi
  git commit -q -m "Vercel deploy $1 ($WHY)" vercel.json
  git push -q -u origin "$br" >/dev/null 2>&1
  n=$(gh api repos/$R/pulls -f title="Vercel deploy $1 ($WHY)" -f head="$br" -f base=main \
    -f body="Automatic: tools/vercel_deploy_now.sh (skill/FA_deploy.MD)" --jq .number)
  for i in 1 2 3 4 5; do   # main may move (bot commits) -> "Base branch was modified": retry
    sha=$(gh api -X PUT repos/$R/pulls/$n/merge -f merge_method=squash --jq .sha 2>/dev/null) && break
    sleep 8
  done
  echo "$sha"
}
on=$(flip on);   echo "deploy commit: $on"
sleep 25         # let Vercel pick up the push before it is switched off again
off=$(flip off); echo "switched off again: $off"
git checkout -q "$START" 2>/dev/null || true
echo "Check: gh api repos/$R/commits/$on/status  (Vercel status on the deploy commit only)"
