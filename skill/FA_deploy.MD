# FAshion deploys: GitHub always, Vercel only on request

Kuoyi's rule (2026-12-25): Vercel deploys use up the plan quota quickly. Every update goes to GitHub
(merge to main as usual, auto-merge rule unchanged), but **Vercel (https://fashion-hawke.vercel.app) deploys
only when Kuoyi asks for a release page or a JKP rebuild**.

## How it works

- `vercel.json` `ignoreCommand` runs `tools/vercel_ignore.sh`. It deploys only when the commit message
  (`VERCEL_GIT_COMMIT_MESSAGE`) contains `[deploy]` (case-insensitive). Everything else, including PR
  preview builds and the bot commits from `fa_pack.yml`, is skipped.
- GitHub Pages (https://kuoyichen.github.io/FAoutput/...) still updates on every merge, so new pages can be
  checked there without a Vercel deploy.
- `sh_index.yml` copies a `[deploy]` tag from the commit that triggered it onto its own "shape lists" commit,
  so the deployed site gets the refreshed lists too.
- `fa_pack.yml` needs no deploy: the homepage Download button reads `download/latest.json` from
  raw.githubusercontent.com.

## When to add `[deploy]`

Only when Kuoyi asked for one of these in the request:
1. Writing / updating a **release page** (new Release #N page, homepage card).
2. **Rebuilding JKP** (JKPnnn.vNNN LIB build).
3. He explicitly says to update Vercel.

Squash merge with the tag in the title:

```
gh api -X PUT repos/kuoyichen/FAoutput/pulls/<n>/merge -f merge_method=squash \
  -f commit_title="Release #NN: ... (#<n>) [deploy]"
```

Careful: the tag is matched anywhere in the message, and a squash merge copies the branch commit
messages into the body. Never write the literal tag in a commit message unless you mean to deploy
(say "deploy tag" instead).

Forgot the tag, or Kuoyi OKs a deploy later (e.g. homepage antivirus note, PR #1147/#1148, deployed 2026-12-26)?
Push/merge a tiny follow-up commit whose message has `[deploy]`.
Check: `gh api repos/kuoyichen/FAoutput/commits/<sha>/status` shows a Vercel status, then curl the live page.

## Release page view counts (2026-12-25)

Every release page ends with `<script src="fa_views.js" defer></script>` (homepage: `tools/fa_views.js`).
It counts one view per browser per 12 h through `api/views.js` (Blob file `views/counts.json`) and shows
the count after the page's "Release #N" kicker and under the number on the homepage card.
**Add that script tag to every new release page.** The counter needs no deploy per page; only changes
to `api/views.js` itself need a Vercel deploy.
