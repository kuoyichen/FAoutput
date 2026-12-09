// Music scheme upload for tools/snd_editor.html ("Music scheme": one long MP3 cut into every FA music track).
// All files of a scheme go to Music_scheme/NNN/ on main of kuoyichen/FAoutput in ONE commit (one Vercel deploy at most):
//   POST { check: true, adminKey }                      -> { admin, githubConfigured, next: "003" }
//   POST { adminKey, op: "blob", content: <base64> }    -> { sha }      (git blob, no commit yet; one per file)
//   POST { adminKey, op: "commit", folder: "003", files: [{ name, sha }], message } -> { ok, sha, commitUrl, folder }
//   POST { op: "list" }                                 -> { folders: [{ name, count, files: [names] }] }   (no key needed)
//   POST { adminKey, op: "rename", from: "001", to: "001_rock" } / { adminKey, op: "delete", folder: "002" } -> { ok, commitUrl }
//   commit with replace: true writes into an existing folder (its old files are dropped).
// Every write rebuilds the Music_scheme tree from the current main head and adds ONE commit.
// Only the site admin can write: adminKey must equal MISSIONS_ADMIN_KEY. Needs GITHUB_TOKEN (Contents read/write) in Vercel.
import { timingSafeEqual } from "node:crypto";
import { adminKey, rateLimited } from "./_missions.js";

const REPO = "kuoyichen/FAoutput", BRANCH = "main", ROOT = "Music_scheme";
const DIR_RE = /^[A-Za-z0-9_\-]{1,40}$/;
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
// current main head, its root tree and the Music_scheme children [{ name, type: "tree"|"blob", sha }]
async function msState() {
  const ref = await gh(`git/ref/heads/${BRANCH}`); if (!ref.ok) throw new Error(`GitHub ref failed (${ref.status})`);
  const head = ref.j.object.sha, hc = await gh(`git/commits/${head}`); if (!hc.ok) throw new Error(`GitHub commit read failed (${hc.status})`);
  const root = await gh(`git/trees/${hc.j.tree.sha}`); if (!root.ok) throw new Error(`GitHub tree read failed (${root.status})`);
  const ms = (root.j.tree || []).find(e => e.path === ROOT && e.type === "tree");
  let children = [];
  if (ms) { const t = await gh(`git/trees/${ms.sha}`); if (!t.ok) throw new Error(`GitHub tree read failed (${t.status})`); children = t.j.tree.map(e => ({ name: e.path, type: e.type, sha: e.sha })); }
  return { head, rootTree: hc.j.tree.sha, children };
}
// write Music_scheme = children on top of the head in one commit
async function msWrite(st, children, message) {
  if (!children.length) {   // git cannot hold an empty folder: keep a README
    const b = await gh("git/blobs", { method: "POST", body: JSON.stringify({ content: Buffer.from("Music schemes from tools/snd_editor.html (Music scheme panel). One folder per scheme.\n").toString("base64"), encoding: "base64" }) });
    if (!b.ok) throw new Error(`GitHub blob failed (${b.status})`);
    children = [{ name: "README.md", type: "blob", sha: b.j.sha }];
  }
  const mt = await gh("git/trees", { method: "POST", body: JSON.stringify({ tree: children.map(c => ({ path: c.name, mode: c.type === "tree" ? "040000" : "100644", type: c.type, sha: c.sha })) }) });
  if (!mt.ok) throw new Error(`GitHub tree failed (${mt.status}): ${mt.j.message || ""}`);
  const rt = await gh("git/trees", { method: "POST", body: JSON.stringify({ base_tree: st.rootTree, tree: [{ path: ROOT, mode: "040000", type: "tree", sha: mt.j.sha }] }) });
  if (!rt.ok) throw new Error(`GitHub tree failed (${rt.status}): ${rt.j.message || ""}`);
  const c = await gh("git/commits", { method: "POST", body: JSON.stringify({ message, tree: rt.j.sha, parents: [st.head] }) });
  if (!c.ok) throw new Error(`GitHub commit failed (${c.status}): ${c.j.message || ""}`);
  const up = await gh(`git/refs/heads/${BRANCH}`, { method: "PATCH", body: JSON.stringify({ sha: c.j.sha, force: false }) });
  if (!up.ok) throw new Error(`GitHub update failed (${up.status}): ${up.j.message || ""} (main moved, try again)`);
  return { sha: c.j.sha, commitUrl: c.j.html_url };
}
function nextOf(children) {   // next number after every folder that starts with 3 digits (001, 002_rock …)
  const nums = children.filter(c => c.type === "tree" && /^\d{3}/.test(c.name)).map(c => +c.name.slice(0, 3));
  return String((nums.length ? Math.max(...nums) : 0) + 1).padStart(3, "0");
}
async function nextFolder() { try { return nextOf((await msState()).children); } catch { return "001"; } }

export function OPTIONS() { return new Response(null, { status: 204, headers: CORS }); }

export async function POST(request) {
  let body;
  try { body = await request.json(); } catch { return json({ error: "bad-json" }, 400); }
  if (rateLimited(request, 400, 60 * 60 * 1000)) return json({ error: "Too many requests, try again later" }, 429);
  if (body.check) return json({ admin: isAdmin(body.adminKey), adminConfigured: !!adminKey(), githubConfigured: !!ghToken(), next: ghToken() ? await nextFolder() : null });
  if (body.op === "list") {
    if (!ghToken()) return json({ error: "GITHUB_TOKEN is not set in Vercel" }, 503);
    try {
      const st = await msState(), folders = [];
      for (const c of st.children.filter(c => c.type === "tree").sort((a, b) => a.name.localeCompare(b.name))) {
        const t = await gh(`git/trees/${c.sha}`);
        const files = t.ok ? t.j.tree.filter(e => e.type === "blob").map(e => e.path) : [];
        folders.push({ name: c.name, count: files.length, files });
      }
      return json({ folders, next: nextOf(st.children) });
    } catch (e) { return json({ error: String(e && e.message || e) }, 502); }
  }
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
      const folder = String(body.folder || ""), replace = !!body.replace;
      if (!(replace ? DIR_RE.test(folder) : /^\d{3}$/.test(folder))) return json({ error: "bad folder" }, 400);
      const files = Array.isArray(body.files) ? body.files : [];
      if (!files.length || files.length > 300) return json({ error: "bad file list" }, 400);
      for (const f of files) if (!NAME_RE.test(String(f.name || "")) || !/^[0-9a-f]{40}$/.test(String(f.sha || ""))) return json({ error: `bad file ${f.name}` }, 400);
      const st = await msState(), old = st.children.find(c => c.name === folder);
      if (old && !replace) return json({ error: `${ROOT}/${folder} already exists` }, 409);
      if (!old && replace) return json({ error: `${ROOT}/${folder} does not exist` }, 404);
      const ft = await gh("git/trees", { method: "POST", body: JSON.stringify({ tree: files.map(f => ({ path: f.name, mode: "100644", type: "blob", sha: f.sha })) }) });
      if (!ft.ok) return json({ error: `GitHub tree failed (${ft.status}): ${ft.j.message || ""}` }, 502);
      const children = st.children.filter(c => c.name !== folder).concat([{ name: folder, type: "tree", sha: ft.j.sha }]);
      const message = String(body.message || "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, 200) || `Music scheme ${folder}`;
      const r = await msWrite(st, children, message);
      return json({ ok: true, folder, ...r });
    }
    if (body.op === "rename") {
      const from = String(body.from || ""), to = String(body.to || "");
      if (!DIR_RE.test(from) || !DIR_RE.test(to)) return json({ error: "Folder names: 1-40 letters, digits, _ or -" }, 400);
      const st = await msState(), c = st.children.find(x => x.name === from && x.type === "tree");
      if (!c) return json({ error: `${ROOT}/${from} does not exist` }, 404);
      if (st.children.some(x => x.name === to)) return json({ error: `${ROOT}/${to} already exists` }, 409);
      const r = await msWrite(st, st.children.map(x => x === c ? { ...x, name: to } : x), `Music scheme: rename ${from} -> ${to}`);
      return json({ ok: true, ...r });
    }
    if (body.op === "delete") {
      const folder = String(body.folder || "");
      if (!DIR_RE.test(folder)) return json({ error: "bad folder" }, 400);
      const st = await msState();
      if (!st.children.some(x => x.name === folder && x.type === "tree")) return json({ error: `${ROOT}/${folder} does not exist` }, 404);
      const r = await msWrite(st, st.children.filter(x => x.name !== folder), `Music scheme: delete ${folder}`);
      return json({ ok: true, ...r });
    }
    return json({ error: "bad op" }, 400);
  } catch (e) {
    return json({ error: String(e && e.message || e) }, 500);
  }
}
