// node flow_faces.cjs IN.SH OUT.json [vars-json] : faces FA draws (sh_flow), with their vertex buffers
const fs = require('fs'), path = require('path');
const F = require(path.join(__dirname, '..', 'stable_part', 'flow.cjs'));
const u8 = new Uint8Array(fs.readFileSync(process.argv[2]));
const opts = process.argv[4] ? JSON.parse(process.argv[4]) : {};
const R = F.run(u8, opts);
fs.writeFileSync(process.argv[3], JSON.stringify({
  error: R.error || null, unknown: R.unknown,
  bufs: R.bufs.map(b => ({ o: b.o, n: b.n, slot: b.slot, inst: b.inst })),
  insts: R.insts.map(I => ({ at: I.at, parent: I.parent, pos: I.pos, rot: I.rot })),
  faces: R.faces.map(f => ({ o: f.o, end: f.end, fl: f.fl, col: f.col, idx: f.idx, uv: f.uv, inst: f.inst, pts: f.pts, src: f.src, seq: f.seq })),
}));
