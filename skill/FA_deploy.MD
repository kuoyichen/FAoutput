# FAshion deploys: GitHub always, Vercel only on request

Kuoyi's rule (2026-12-25): Vercel deploys use up the plan quota quickly. Every update goes to GitHub
(merge to main as usual, auto-merge rule unchanged), but **Vercel (https://fashion-hawke.vercel.app) deploys
only when Kuoyi asks for a release page or a JKP rebuild**.

## How it works (since 2026-12-28, no setup on Kuoyi's side)

- `vercel.json` has `git.deploymentEnabled: false`: pushes / PR branches create NO Vercel deployment.
  (The earlier ignoreCommand skip still created a canceled deployment per push, and those counted toward
  the Hobby daily deployment limit -> "Deployment rate limited".)
- To deploy (ONLY when Kuoyi asked for a release page, a JKP rebuild, or a Vercel update): merge the work as
  usual, then run `bash tools/vercel_deploy_now.sh "Release #NN"`. It merges two tiny PRs: vercel.json
  `{"main": true, "claude/*": false}` (Vercel reads vercel.json from the pushed commit, so the merge to
  main deploys current main, while the claude/* toggle branch makes no preview copy), then `false` again
  (that push creates nothing). Plain `true` or `{"main": true}` also deployed a preview of the toggle
  branch (2 copies per deploy); the claude/* key fixed it (verified 2027-01-01, PRs #1401/#1402). The toggle
  branch must be claude/* (other new refs are refused by the cloud proxy). Check the deploy commit has a
  Vercel status, then curl the live page.
- Never leave `deploymentEnabled: true` on main. Don't put `true` in a normal PR.
- GitHub Pages (https://kuoyichen.github.io/FAoutput/...) still updates on every merge.
- `fa_pack.yml` needs no deploy: the homepage Download button reads `download/latest.json` from
  raw.githubusercontent.com.

## Release page view counts (2026-12-25)

Every release page ends with `<script src="fa_views.js" defer></script>` (homepage: `tools/fa_views.js`).
It counts one view per browser per 12 h through `api/views.js` (Blob file `views/counts.json`) and shows
the count after the page's "Release #N" kicker and under the number on the homepage card.
**Add that script tag to every new release page.** The counter needs no deploy per page; only changes
to `api/views.js` itself need a Vercel deploy.
