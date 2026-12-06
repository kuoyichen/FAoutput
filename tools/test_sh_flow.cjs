#!/usr/bin/env node
// Regression check for the SH parser used by the SH Editor, PT Editor and viewers (tools/sh_editor_core.js).
// For every .SH under the given folders (default: SH/):
//   1. tools/sh_flow.js runs the shape like FA.EXE (bytecode + the x86 of every F0 block) without an aircraft object;
//   2. SHCore.parseModel + polys (gear down, default loadout) must draw exactly the faces FA draws: same face records at the
//      same corners (±0.75 unit), nothing missing, nothing extra;
//   3. Save with no edits (SHCore.buildFile) must give the file back byte for byte.
// Shapes the interpreter cannot follow (smoke, fire, clouds and other effects) are listed as "not checked".
// Usage: node tools/test_sh_flow.cjs [folder or .SH ...]   e.g.  node tools/test_sh_flow.cjs SH C:\Temp\FAoutput
// Exit code 1 when a checked shape differs from FA or a save is not byte-identical.
"use strict";
const fs = require("fs"), path = require("path");
const T = path.join(__dirname, "/");
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(T + file, "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), Flow = loadUMD("sh_flow.js", () => X86);
globalThis.SHFlow = Flow;
const Core = loadUMD("sh_editor_core.js");

const same = (A, B, t = 0.75) => {
  if (A.length !== B.length) return false;
  for (let s = 0; s < A.length; s++) { let ok = true; for (let k = 0; k < A.length && ok; k++) { const a = A[k], b = B[(k + s) % B.length]; ok = Math.abs(a[0] - b[0]) <= t && Math.abs(a[1] - b[1]) <= t && Math.abs(a[2] - b[2]) <= t; } if (ok) return true; }
  return false;
};
function check(u8) {
  const M = Core.parseModel(u8);
  const save = Buffer.compare(Buffer.from(Core.buildFile(M).bytes), Buffer.from(u8)) === 0;
  if (!M.flow || M.flow.skipped) return { M, save, skipped: true };
  const P = Core.polys(M, { on: { _PLgearDown: 1 } }), V = Flow.run(u8, { obj: false });
  const byO = new Map(); for (const p of P) { const q = byO.get(p.face.o) || []; q.push(p); byO.set(p.face.o, q); }
  const used = new Set(), miss = [];
  for (const g of V.faces) {
    if (g.pts.some(p => !p) || new Set(g.idx).size < g.idx.length) continue;   // degenerate (repeated corner): not drawn
    const c = (byO.get(g.o) || []).find(p => !used.has(p) && same(p.pts, g.pts)) || (byO.get(g.o) || []).find(p => same(p.pts, g.pts));
    if (c) used.add(c); else miss.push(g.o);
  }
  const extra = P.filter(p => !used.has(p)).map(p => p.face.o);
  return { M, save, miss, extra, fa: V.faces.length, drawn: P.length };
}
const files = [];
const add = p => { const st = fs.statSync(p); if (st.isDirectory()) { for (const f of fs.readdirSync(p)) add(path.join(p, f)); } else if (/\.sh$/i.test(p) && st.size > 64) files.push(p); };
for (const a of process.argv.length > 2 ? process.argv.slice(2) : [path.join(__dirname, "..", "SH")]) add(a);
let ok = 0, bad = 0, skipped = 0; const t0 = Date.now(), rows = [];
for (const f of files) {
  const u8 = new Uint8Array(fs.readFileSync(f)); let r;
  try { r = check(u8); } catch (e) { rows.push(`ERROR  ${f}: ${e.message}`); bad++; continue; }
  if (!r.M.faces.length) continue;
  if (!r.save) { rows.push(`SAVE   ${f}: save without edits is not byte-identical`); bad++; continue; }
  if (r.skipped) { skipped++; rows.push(`-      ${f}: not checked (${r.M.flow && r.M.flow.matched === 0 ? "FA run and parser disagree completely" : "code the interpreter does not follow"})`); continue; }
  if (r.miss.length || r.extra.length) { bad++; rows.push(`DIFF   ${f}: FA draws ${r.fa}, editors ${r.drawn}; missing ${r.miss.length} (@${r.miss.slice(0, 4).map(x => x.toString(16)).join(",")}), extra ${r.extra.length} (@${r.extra.slice(0, 4).map(x => x.toString(16)).join(",")})`); continue; }
  ok++;
  if (process.env.VERBOSE) rows.push(`OK     ${f}: ${r.fa} faces (${JSON.stringify(r.M.flow)})`);
}
console.log(rows.join("\n"));
console.log(`\n${files.length} SH files: ${ok} draw exactly what FA draws, ${bad} differ, ${skipped} not checked (${((Date.now() - t0) / 1000).toFixed(1)} s)`);
process.exit(bad ? 1 : 0);
