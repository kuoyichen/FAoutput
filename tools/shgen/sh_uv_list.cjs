// List the UV polygons of every textured face SHCore finds in an SH (all LODs, gear up and down, stores off).
// usage: node sh_uv_list.cjs FILE.SH  -> JSON [[faceOffsetInCODE, [[u,v],...]], ...] on stdout
const fs = require("fs"), path = require("path"), T = path.join(__dirname, "..") + "/"; global.self = global;
function loadUMD(f, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(f, "utf8"))(m, m.exports, req || (x => { throw x }), global); return m.exports; }
const X86 = loadUMD(T + "sh_x86.js"); const Flow = loadUMD(T + "sh_flow.js", () => X86);
const C = loadUMD(T + "sh_editor_core.js", (x) => /x86/.test(x) ? X86 : Flow);
const M = C.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));
const out = new Map();
for (const g of [0, 1]) for (const p of C.polys(M, { scale: false, on: { _PLgearDown: g } }))
  if (p.uv) out.set(p.face.o, p.uv);
for (const f of (M.faces || [])) if (f.uv && !out.has(f.o)) out.set(f.o, f.uv);
process.stdout.write(JSON.stringify([...out.entries()]));
