// Dump F51.SH's cockpit (transparent canopy glass, pilot, instrument panel and cockpit pictures) to JSON for bf109.py.
// Kuoyi 2026-12-05: generated shapes reuse the donor SH's canopy glass and pilot faces + texture.
// Faces: textured lod-0 faces whose centre is in the canopy box |x| < 6, -4.5 < fwd < 13.5, up > 0.5 (F51 units).
// Usage: node f51_cockpit_dump.cjs SH/F51.SH f51_cockpit.json
const fs = require('fs'), path = require('path');
const m = { exports: {} };
new Function('module', 'exports', fs.readFileSync(path.join(__dirname, '../../sh_editor_core.js'), 'utf8'))(m, m.exports);
const S = m.exports;
const M = S.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));
const out = [];
for (const f of M.faces) {
  if (f.lod !== 0 || !f.uv) continue;
  const P = f.refs.map(r => S.worldOf(M, r[0], r[1]));
  const c = [0, 1, 2].map(k => P.reduce((a, p) => a + p[k], 0) / P.length);
  if (Math.abs(c[0]) < 6 && c[1] > -4.5 && c[1] < 13.5 && c[2] > 0.5) out.push({ o: f.o, fl: f.fl, col: f.col, pts: P, uv: f.uv });
}
fs.writeFileSync(process.argv[3], JSON.stringify(out));
console.log(out.length, 'faces');
