// Recompute FC normals + plane points of the faces that use given main-buffer vertex indices (after su27_nozzle_round.py).
// usage: node su27_renorm.cjs IN.SH OUT.SH   (faces with a LOD 0 point at fwd -58, |x| 5..18 = the nozzle rings)   (same rule as su27-real v1 renorm.cjs: keep if cos>0.995 and dist<=0.75)
const fs = require('fs'), path = require('path');
const S = (() => { const m = { exports: {} }; new Function('module', 'exports', fs.readFileSync(path.join(__dirname, '..', '..', 'sh_editor_core.js'), 'utf8'))(m, m.exports); return m.exports; })();
const [, , inF, outF] = process.argv;
const b = new Uint8Array(fs.readFileSync(inF)); const M = S.parseModel(b), c = b.subarray(M.pe.ro, M.pe.ro + M.pe.vs), dv = new DataView(c.buffer, c.byteOffset, c.byteLength);
let fixed = 0; const seen = new Set();
for (const f of M.faces) {
  if (seen.has(f.o) || !f.nrm || f.lod !== 0) continue; seen.add(f.o);
  if (!f.refs.some(r => { const p = M.verts[r[0]].p; return p[1] === -58 && Math.abs(p[0]) >= 5 && Math.abs(p[0]) <= 18; })) continue;
  const P = f.refs.map(r => M.verts[r[0]].p), n = S.faNormal(P); if (!n) { console.log('degenerate', f.o.toString(16)); continue; }
  const L = Math.hypot(...f.nrm), cs = (n[0] * f.nrm[0] + n[1] * f.nrm[1] + n[2] * f.nrm[2]) / L;
  const dist = Math.max(...P.map(p => Math.abs((p[0] - f.pt[0]) * n[0] + (p[2] - f.pt[1]) * n[1] + (p[1] - f.pt[2]) * n[2])));
  if (cs > 0.995 && dist <= 0.75) continue;
  const nn = n.map(x => Math.round(x * 32767)); let pt = null;
  for (const p of P) { const q = [p[0], p[2], p[1]]; if (!f.small || q.every(x => Math.abs(x) <= 127)) { pt = q; break; } }
  if (!pt) continue;
  nn.forEach((x, j) => dv.setInt16(f.o + 5 + 2 * j, x, true)); pt.forEach((x, j) => f.small ? dv.setInt8(f.o + 11 + j, x) : dv.setInt16(f.o + 11 + 2 * j, x, true)); fixed++;
  console.log('renormal', f.o.toString(16));
}
console.log('renormal', fixed); fs.writeFileSync(outF, b);
