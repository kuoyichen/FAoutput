// Kuoyi 2026-12-25: he raised the F-4E nose 1 unit in the SH Editor (main LOD body ring 74, NOSE + GUN parts); this raises the two
// low-detail noses (verts at fwd >= 74 in the LOD buffers) by the same 1 unit and recomputes the plane (normal + point) of every face
// that uses them.  Usage: node f4e_lod_nose.cjs IN.SH OUT.SH [buf,buf]   (default LOD buffers 142,145 of the F4E family SH)
// Normals are stored (x, up, fwd) = -(winding normal); plane point = rounded face centre (int8 when the face is 'small').
const fs = require('fs'), Module = require('module'), path = require('path');
const core = path.join(__dirname, '..', '..', 'sh_editor_core.js');
const m = new Module(core); m._compile(fs.readFileSync(core, 'utf8'), core); const C = m.exports.SHCore || m.exports;
const [inp, out, bl] = process.argv.slice(2); const BUFS = new Set((bl || '142,145').split(',').map(Number));
const b = Buffer.from(fs.readFileSync(inp)), M = C.parseModel(new Uint8Array(b)), B = 0x400;
const ids = []; M.verts.forEach((v, i) => { if (BUFS.has(v.buf) && v.p[1] >= 74) ids.push(i); });
const V = M.verts.map(v => v.p.slice());
for (const i of ids){ const at = B + M.verts[i].at; const w = [b.readInt16LE(at), b.readInt16LE(at + 2), b.readInt16LE(at + 4)];
  if (w.join() !== M.verts[i].p.join()) throw new Error('vertex layout ' + i); V[i][2] += 1; b.writeInt16LE(V[i][2], at + 4); }
const S = new Set(ids), seen = new Set(); let nf = 0;
const rne = x => { const f = Math.floor(x), d = x - f; return d > 0.5 ? f + 1 : d < 0.5 ? f : (f % 2 === 0 ? f : f + 1); };   // round half to even (as the tested build)
const cr = (a, c) => [a[1]*c[2]-a[2]*c[1], a[2]*c[0]-a[0]*c[2], a[0]*c[1]-a[1]*c[0]];
for (const F of M.faces){ if (seen.has(F.rec) || !F.refs.some(r => S.has(r[0]))) continue; seen.add(F.rec);
  const P = F.refs.map(r => V[r[0]]); let n = [0, 0, 0];
  for (let k = 0; k < P.length; k++){ const c = cr(P[k], P[(k + 1) % P.length]); n = n.map((x, j) => x + c[j]); }
  const L = Math.hypot(...n), u = n.map(x => x / L), o = B + F.rec;
  const nrm = [-u[0], -u[2], -u[1]].map(x => rne(x * 32767));
  const old = [0, 2, 4].map(k => b.readInt16LE(o + 5 + k)); if (old.join() !== F.nrm.join()) throw new Error('face layout ' + F.rec);
  if (old[0]*nrm[0] + old[1]*nrm[1] + old[2]*nrm[2] <= 0) throw new Error('normal flipped ' + F.rec);
  const c = [0, 1, 2].map(j => P.reduce((s, p) => s + p[j], 0) / P.length), pt = [c[0], c[2], c[1]].map(rne);
  nrm.forEach((x, k) => b.writeInt16LE(x, o + 5 + 2*k));
  pt.forEach((x, k) => F.small ? b.writeInt8(x, o + 11 + k) : b.writeInt16LE(x, o + 11 + 2*k)); nf++; }
fs.writeFileSync(out, b); console.log(`raised ${ids.length} LOD nose verts, ${nf} face planes recomputed -> ${out}`);
