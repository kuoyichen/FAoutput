// Music scheme upload for tools/snd_editor.html ("Music scheme": one long MP3 cut into every FA music track).
// All files of a scheme go to Music_scheme/NNN/ on main of kuoyichen/FAoutput in ONE commit (one Vercel deploy at most):
//   POST { check: true, adminKey }                      -> { admin, githubConfigured, next: "003" }
//   POST { adminKey, op: "blob", content: <base64> }    -> { sha }      (git blob, no commit yet; one per file)
//   POST { adminKey, op: "commit", folder: "003", files: [{ name, sha }], message } -> { ok, sha, commitUrl, folder }
// Only the site admin can write: adminKey must equal MISSIONS_ADMIN_KEY. Needs GITHUB_TOKEN (Contents read/write) in Vercel.
import { timingSafeEqual } from "node:crypto";
import { adminKey, rateLimited } from "./_missions.js";

const REPO = "kuoyichen/FAoutput", BRANCH = "main", ROOT = "Music_scheme";
const NAME_RE = /^[A-Z0-9_~\-&^$!#%@]{1,8}\.(11K|8K|5K|TXT)$/;
const CORS = { "access-control-allow-origin": "*", "access-control-allow-methods": "POST, OPTIONS", "access-control-allow-headers": "content-type" };
const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json", "cache-control": "no-store", ...CORS } });
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };
const isAdmin = k => !!adminKey() && !!k && same(String(k).trim(), adminKey());
const ghToken = () => String(process.env.GITHUB_TOKEN || process.env.FASHION_GITHUB_TOKEN || "").trim();

async function gh(path, init = {}) {
  const r = await fetch(`https://api.github.com/repos/${REPO}/${path}`, { ...init, headers: {
    authorization: `Bearer ${ghToken()}`, accept: "application/vnd.github+json", "x-github-api-version": "2022-11-28", "user-agent": "fashion-music-scheme",
    ...(init.body ? { "content-type": "application/json" } : {}) } });
  const j = await r.json().catch(() => ({}));
  return { ok: r.ok, status: r.status, j };
}
async function nextFolder() {
  const r = await gh(`contents/${ROOT}?ref=${BRANCH}`);
  if (!r.ok) return "001";
  const nums = (Array.isArray(r.j) ? r.j : []).filter(x => x.type === "dir" && /^\d{3}$/.test(x.name)).map(x => +x.name);
  return String((nums.length ? Math.max(...nums) : 0) + 1).padStart(3, "0");
}

export function OPTIONS() { return new Response(null, { status: 204, headers: CORS }); }

export async function POST(request) {
  let body;
  try { body = await request.json(); } catch { return json({ error: "bad-json" }, 400); }
  if (rateLimited(request, 400, 60 * 60 * 1000)) return json({ error: "Too many requests, try again later" }, 429);
  if (body.check) return json({ admin: isAdmin(body.adminKey), adminConfigured: !!adminKey(), githubConfigured: !!ghToken(), next: ghToken() ? await nextFolder() : null });
  if (!adminKey()) return json({ error: "MISSIONS_ADMIN_KEY is not set in Vercel" }, 503);
  if (!isAdmin(body.adminKey)) return json({ error: "Wrong admin key" }, 403);
  if (!ghToken()) return json({ error: "GITHUB_TOKEN is not set in Vercel (a token with Contents read/write on kuoyichen/FAoutput)" }, 503);
  try {
    if (body.op === "blob") {
      const b64 = String(body.content || "");
      if (!b64 || b64.length > 4 * 1024 * 1024) return json({ error: "bad size" }, 400);
      const r = await gh("git/blobs", { method: "POST", body: JSON.stringify({ content: b64, encoding: "base64" }) });
      if (!r.ok) return json({ error: `GitHub blob failed (${r.status}): ${r.j.message || ""}` }, 502);
      return json({ sha: r.j.sha });
    }
    if (body.op === "commit") {
      const folder = String(body.folder || "");
      if (!/^\d{3}$/.test(folder)) return json({ error: "bad folder" }, 400);
      const files = Array.isArray(body.files) ? body.files : [];
      if (!files.length || files.length > 300) return json({ error: "bad file list" }, 400);
      for (const f of files) if (!NAME_RE.test(String(f.name || "")) || !/^[0-9a-f]{40}$/.test(String(f.sha || ""))) return json({ error: `bad file ${f.name}` }, 400);
      const ex = await gh(`contents/${ROOT}/${folder}?ref=${BRANCH}`);
      if (ex.ok) return json({ error: `${ROOT}/${folder} already exists` }, 409);
      const ref = await gh(`git/ref/heads/${BRANCH}`); if (!ref.ok) return json({ error: `GitHub ref failed (${ref.status})` }, 502);
      const head = ref.j.object.sha, hc = await gh(`git/commits/${head}`); if (!hc.ok) return json({ error: `GitHub commit read failed (${hc.status})` }, 502);
      const tree = await gh("git/trees", { method: "POST", body: JSON.stringify({ base_tree: hc.j.tree.sha,
        tree: files.map(f => ({ path: `${ROOT}/${folder}/${f.name}`, mode: "100644", type: "blob", sha: f.sha })) }) });
      if (!tree.ok) return json({ error: `GitHub tree failed (${tree.status}): ${tree.j.message || ""}` }, 502);
      const message = String(body.message || "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, 200) || `Music scheme ${folder}`;
      const c = await gh("git/commits", { method: "POST", body: JSON.stringify({ message, tree: tree.j.sha, parents: [head] }) });
      if (!c.ok) return json({ error: `GitHub commit failed (${c.status}): ${c.j.message || ""}` }, 502);
      const up = await gh(`git/refs/heads/${BRANCH}`, { method: "PATCH", body: JSON.stringify({ sha: c.j.sha, force: false }) });
      if (!up.ok) return json({ error: `GitHub update failed (${up.status}): ${up.j.message || ""} (try again)` }, 502);
      return json({ ok: true, folder, sha: c.j.sha, commitUrl: c.j.html_url });
    }
    return json({ error: "bad op" }, 400);
  } catch (e) {
    return json({ error: String(e && e.message || e) }, 500);
  }
}
