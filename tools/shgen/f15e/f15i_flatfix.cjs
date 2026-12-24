// F-15I: Gouraud faces (flag 0x02) that core.parseModel does not reach (so f15i_look.py never fixed them) blend the vertex
// colour indexes of the camo neighbours -> pink/blue streaks (Kuoyi 2026-12-25: 0x3356 beside the CFT front, gear-door
// area). FA blends INDEXES, so in a mixed-colour model they must be flat: clear 0x02 on every such face.
// usage: node f15i_flatfix.cjs IN.SH OUT.SH
const S = require('../f15/core.cjs'), fs = require('fs');
const [, , inF, outF] = process.argv;
const u8 = new Uint8Array(fs.readFileSync(inF)); const M = S.parseModel(u8); const pe = S.peInfo(u8);
const c = u8.subarray(pe.ro, pe.ro + pe.vs); const dv = new DataView(c.buffer, c.byteOffset, c.byteLength);
const known = new Set(M.faces.map(f => f.o)); const done = [];
for (let o = 0; o < c.length - 6; o++) {
  if (c[o] !== 0xFC || known.has(o)) continue;
  const f = S.readFace(c, dv, o, c.length); if (!f || !f.nrm || f.n < 3 || f.n > 12) continue;
  if (Math.abs(Math.hypot(...f.nrm) - 32767) > 40 || !(f.fl & 0x02) || (f.fl & 0x04)) continue;
  dv.setUint16(o + 1, f.fl & ~0x02, true); done.push(o.toString(16));
}
fs.writeFileSync(outF, u8); console.log(outF, 'flat:', done.join(' '));
