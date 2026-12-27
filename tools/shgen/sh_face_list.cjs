// One JSON line per face SHCore finds (main view, gear up): {o: CODE offset, fl, col, uv, v: [[x, fwd, up]...]}
// usage: node sh_face_list.cjs FILE.SH
const fs = require("fs"), path = require("path"), T = path.join(__dirname, "..") + "/"; global.self = global;
function loadUMD(f, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(f, "utf8"))(m, m.exports, req || (x => { throw x }), global); return m.exports; }
const X86 = loadUMD(T + "sh_x86.js"); const Flow = loadUMD(T + "sh_flow.js", () => X86);
const C = loadUMD(T + "sh_editor_core.js", (x) => /x86/.test(x) ? X86 : Flow);
const M = C.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));
const seen=new Set();
for (const p of C.polys(M, { scale: false, on: { _PLgearDown: 0 } })) {
  if (seen.has(p.face.o)) continue; seen.add(p.face.o);
  const f=p.face; const v=p.v||p.verts||p.pts;
  console.log(JSON.stringify({o:f.o, fl:f.flags??f.fl, col:f.color??f.col, uv:p.uv||null, v}));
}
