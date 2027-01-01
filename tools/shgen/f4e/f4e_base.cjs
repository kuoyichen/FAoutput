// F-4E base from F4J_4.SH (the F4J chain input): the main-LOD radome faces (all corners at fwd >= 74, colour 159)
// are skipped in place (38 jump, same size: every later F4J tool keeps its offsets); f4e_stores.py draws the new
// long nose there.  The two low LODs keep their radome faces with the tip moved to the F-4E tip (109, up -8)
// and their mid ring stretched the same way.
// Usage: node f4e_base.cjs F4J_4.SH OUT.SH
const path = require('path'), fs = require('fs');
// tools/sh_editor_core.js is UMD but the repo package.json says "type": "module": load it as CommonJS by hand
const Mod = require('module'), coreF = path.join(__dirname, '..', '..', 'sh_editor_core.js');
const m = new Mod(coreF); m.filename = coreF; m._compile(fs.readFileSync(coreF, 'utf8'), coreF);
const S = m.exports;
const [, , inF, outF] = process.argv;
const M = S.parseModel(new Uint8Array(fs.readFileSync(inF)));
const MAIN = 0, LOW = new Set([20, 23]);
let del = 0, moved = 0;
for (const f of M.faces) {
  const P = f.refs.map(r => M.verts[r[0]]);
  if (f.lod === 0 && P.every(v => v.buf === MAIN && v.p[1] >= 74) && f.col === 159) { f.del = true; del++; }
}
for (const v of M.verts) {
  if (!LOW.has(v.buf) || v.p[1] <= 75) continue;
  const [x, fw, u] = v.p, t = (fw - 75) / (94 - 75);          // 0 at the ring, 1 at the old tip
  v.p = [x, Math.round(75 + t * (109 - 75)), Math.round(u + t * (-8 - -7))]; moved++;
}
// Kuoyi's hand edits (SH Editor 2026-12-24, C:\\Temp\\FAoutput\\F4\\F4E.SH): the stock left forward fuselage (fwd 55..74) was
// 1 unit narrower than the right; he widened it (x -5 -> -6, -6 -> -7).  Main-LOD vertex index -> new (x, fwd, up).
const KUOYI = {104: [-6, 56, 4], 105: [-7, 55, 4], 117: [-7, 55, -10], 207: [-6, 55, -9], 208: [-6, 56, 4], 209: [-7, 55, 4],
  236: [-6, 74, -1], 242: [-6, 74, -9], 243: [-6, 56, 4], 244: [-6, 55, -9], 245: [-6, 74, -9], 246: [-6, 74, -1],
  247: [-7, 67, -2], 248: [-7, 67, 1], 249: [-7, 63, 2], 250: [-7, 63, -1], 292: [-6, 55, -9], 293: [-7, 55, -10]};
const main0 = M.verts.filter(v => v.buf === MAIN); let hand = 0;
for (const [i, q] of Object.entries(KUOYI)) { const v = main0[+i]; if (v.p[0] !== q[0] + 1 || v.p[1] !== q[1] || v.p[2] !== q[2]) throw new Error('main vertex ' + i + ' is ' + v.p); v.p = q.slice(); hand++; }
const r = S.buildFile(M);
fs.writeFileSync(outF, r.bytes);
console.log(`radome faces skipped ${del}, low-LOD verts moved ${moved}, hand-tuned verts ${hand}`, JSON.stringify(r.report));
