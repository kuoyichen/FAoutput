// View counts for the FAshion release pages (tools/fa_views.js shows them on the homepage cards and each page).
// One small JSON file in the Blob store: views/counts.json = { "<page>": n, ... } (page = file name without .html).
// GET  /api/views                -> { views: { page: n } }
// POST /api/views { page }       -> { page, views }   (the page script sends this at most once per browser per 12 h)
// CORS is open so the GitHub Pages copy of the site can count and show views too.
import { put, head } from "@vercel/blob";
import { configured, rateLimited, blobOpts } from "./_missions.js";

const PATH = "views/counts.json";
const PAGE_RE = /^[a-z0-9_]{1,40}$/;
const MAX_PAGES = 300;
const CORS = { "access-control-allow-origin": "*", "access-control-allow-methods": "GET, POST, OPTIONS", "access-control-allow-headers": "content-type" };
const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", "cache-control": "no-store", ...CORS } });

// counts only go up, so each function instance keeps the highest value it has seen per page;
// that hides a stale CDN read right after a write
const seen = {};
let blobUrl = null, cachedAt = 0;
const merge = c => { for (const [k, v] of Object.entries(c || {})) if (PAGE_RE.test(k) && Number.isFinite(v)) seen[k] = Math.max(seen[k] || 0, Math.floor(v)); return { ...seen }; };

async function read() {
  try {
    if (!blobUrl) blobUrl = (await head(PATH, blobOpts())).url;
  } catch (e) { return merge({}); }          // no file yet
  try {
    const r = await fetch(blobUrl + "?t=" + Date.now(), { cache: "no-store" });
    if (r.ok) merge(await r.json());
  } catch (e) {}
  cachedAt = Date.now();
  return { ...seen };
}

export function OPTIONS() { return new Response(null, { status: 204, headers: CORS }); }

export async function GET() {
  if (!configured()) return json({ error: "not-configured" }, 503);
  const views = Date.now() - cachedAt < 20000 ? { ...seen } : await read();
  return json({ views });
}

export async function POST(request) {
  if (!configured()) return json({ error: "not-configured" }, 503);
  let body; try { body = await request.json(); } catch { return json({ error: "bad-json" }, 400); }
  const page = String(body && body.page || "");
  if (!PAGE_RE.test(page)) return json({ error: "bad-page" }, 400);
  const counts = await read();
  if (rateLimited(request, 60, 60 * 60 * 1000)) return json({ page, views: counts[page] || 0 });
  if (counts[page] == null && Object.keys(counts).length >= MAX_PAGES) return json({ error: "too-many-pages" }, 400);
  counts[page] = (counts[page] || 0) + 1;
  seen[page] = counts[page];
  try {
    const r = await put(PATH, JSON.stringify(counts), { access: "public", addRandomSuffix: false, allowOverwrite: true,
      contentType: "application/json", cacheControlMaxAge: 60, ...blobOpts() });
    blobUrl = r.url;
  } catch (e) { return json({ error: "storage-error", detail: String(e && e.message || e) }, 500); }
  return json({ page, views: counts[page] });
}
