// F-15I (Kuoyi 2026-12-25, F15I_11): the intake side plate in front of / beside the CFT (faces with corners at fwd 47/49/63
// and 27/47/49, |x| 16; L 0x3299 0x1611 / R 0x3335 0x390d in F15I_10) picked up camo texels from its texture box -> make it plain grey: point all of
// its UVs at one 0xFF texel (0xFF = show the face colour, 151) inside the same box. In place, no size change.
// usage: node f15i_greyside.cjs IN.SH PIC OUT.SH
const S = require('../f15/core.cjs'), fs = require('fs');
const [, , inF, picF, outF] = process.argv;
const u8 = new Uint8Array(fs.readFileSync(inF)); const M = S.parseModel(u8); const pe = S.peInfo(u8);
const c = u8.subarray(pe.ro, pe.ro + pe.vs); const dv = new DataView(c.buffer, c.byteOffset, c.byteLength);
const p = fs.readFileSync(picF), w = p.readUInt32LE(2), h = p.readUInt32LE(6), ro = p.readUInt32LE(0x22);
const tex = (u, v) => p[p.readUInt32LE(ro + 4 * (h - v)) + u];
S.placeParts(M, { vars: S.varsFor(M, { _PLgearDown: 1 }) });
const done = [];
for (const f of M.faces) {
  if (f.lod || !f.uv || f.refs.length !== 3 || (f.fl & 0x100)) continue;
  const P = f.refs.map(r => S.worldOf(M, r[0], r[1]));
  if (!P.every(q => Math.abs(Math.abs(q[0]) - 16) < 1)) continue;
  const fw = P.map(q => Math.round(q[1])).sort((a, b) => a - b).join();
  if (fw !== '47,49,63' && fw !== '27,47,49') continue;
  const cu = Math.round(f.uv.reduce((s, q) => s + q[0], 0) / 3), cv = Math.round(f.uv.reduce((s, q) => s + q[1], 0) / 3);
  let best = null;
  for (let r = 0; r < 12 && !best; r++) for (let du = -r; du <= r && !best; du++) for (let dw = -r; dw <= r; dw++)
    if (tex(cu + du, cv + dw) === 0xFF) { best = [cu + du, cv + dw]; break; }
  if (!best) throw new Error('no 0xFF texel near ' + cu + ',' + cv);
  for (let i = 0; i < 3; i++) {
    if (dv.getUint16(f.uvAt + 4 * i, true) !== f.uv[i][0]) throw new Error('uv layout ' + f.o.toString(16));
    dv.setUint16(f.uvAt + 4 * i, best[0], true); dv.setUint16(f.uvAt + 4 * i + 2, best[1], true);
  }
  done.push(f.o.toString(16) + '@' + best);
}
if (done.length !== 4) throw new Error('expected 4 faces, got ' + done.join(' '));
fs.writeFileSync(outF, u8); console.log(outF, 'grey:', done.join(' '));
