#!/bin/bash
# Deploy the FAshion site to Vercel ONCE, only when Kuoyi asks (release page / JKP rebuild / "deploy").
# vercel.json normally has git.deploymentEnabled=false, so pushes to main create NO Vercel deployment.
# This script merges two tiny PRs to main via the GitHub API:
#   1. vercel.json -> deploymentEnabled true   (Vercel deploys this commit = current main)
#   2. vercel.json -> deploymentEnabled false  (back to no deploys; this push creates none)
# Needs only gh with repo access. Usage: bash tools/vercel_deploy_now.sh ["reason"]
set -euo pipefail
R=kuoyichen/FAoutput
WHY="${1:-requested deploy}"
flip() {   # $1 = true|false
  local val=$1 br="vercel-$1-$(date +%s)" sha blob n
  sha=$(gh api repos/$R/git/ref/heads/main --jq .object.sha)
  gh api repos/$R/git/refs -f ref="refs/heads/$br" -f sha="$sha" >/dev/null
  blob=$(gh api "repos/$R/contents/vercel.json?ref=$br" --jq .sha)
  printf '{\n  "git": { "deploymentEnabled": %s }\n}\n' "$val" | base64 -w0 > /tmp/vj.b64
  gh api -X PUT repos/$R/contents/vercel.json -f branch="$br" -f sha="$blob" \
    -f message="Vercel deploymentEnabled=$val ($WHY)" -F content=@/tmp/vj.b64 >/dev/null
  n=$(gh api repos/$R/pulls -f title="Vercel deploymentEnabled=$val ($WHY)" -f head="$br" -f base=main \
    -f body="Automatic: tools/vercel_deploy_now.sh (skill/FA_deploy.MD)" --jq .number)
  gh api -X PUT repos/$R/pulls/$n/merge -f merge_method=squash --jq .sha
  gh api -X DELETE repos/$R/git/refs/heads/$br >/dev/null || true
}
on=$(flip true);  echo "deploy commit: $on"
sleep 20          # let Vercel pick up the push before it is switched off again
off=$(flip false); echo "switched off again: $off"
echo "Check: gh api repos/$R/commits/$on/status  (Vercel status on the first commit only)"
