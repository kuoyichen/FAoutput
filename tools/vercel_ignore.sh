#!/bin/bash
# Vercel "Ignored Build Step" (vercel.json ignoreCommand). Exit 0 = skip the deploy, exit 1 = deploy.
# Kuoyi (2026-12-25): Vercel deploys use up the quota, so normal merges go to GitHub only.
# Vercel deploys ONLY when the commit message carries [deploy]: use it when merging a release page PR
# or a JKP rebuild PR (squash merge: put [deploy] in commit_title). See skill/FA_deploy.MD.
msg="${VERCEL_GIT_COMMIT_MESSAGE:-$(git log -1 --format=%B 2>/dev/null)}"
if printf '%s' "$msg" | grep -qiF '[deploy]'; then
  echo "[deploy] tag found -> deploying"
  exit 1
fi
echo "no [deploy] tag in commit message -> skipping Vercel deploy (GitHub only)"
exit 0
