// PTs for the spine / CFT shapes (f16_spine_cft.py, Kuoyi 2026-12-29), from Kuoyi's own final PTs (repo PT/):
//   F16CC.PT = PT/F16C.PT + CFTs; F16I.PT = PT/F16D.PT + CFTs; F16D (spine) keeps PT/F16D.PT unchanged (shape f16d.SH).
// CFT set: 440-450 US gal = ~3,000 lb fuel, ~900 lb empty (defense-update / Wikipedia F-16 variants, as f16_var_pt.cjs).
// Same hardpoints / loadout / envelope / engine as his PTs.   usage: node f16_cft_pt.cjs REPO_PT_DIR OUTDIR
const fs = require('fs'), path = require('path');
function L(f) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(f, "utf8"))(m, m.exports, require, {}); return m.exports; }
const P = L(path.join(__dirname, '../../pt_core.js'));
const [, , dir, out] = process.argv;
const V = {
  F16CC: { src: 'F16C.PT', n1: 'F-16C+', n2: 'F-16C Blk 52+ CFT' },
  F16I:  { src: 'F16D.PT', n1: 'F-16I',  n2: 'F-16I Sufa' },
};
for (const [name, v] of Object.entries(V)) {
  const pt = P.parse(fs.readFileSync(path.join(dir, v.src), 'latin1'));
  const e0 = P.getF(pt, 'emptyWt'), f0 = P.getF(pt, 'fuel'), m0 = P.getF(pt, 'maxWt');
  P.setStr(pt, 'ot_names', 0, v.n1); P.setStr(pt, 'ot_names', 1, v.n2); P.setStr(pt, 'ot_names', 2, name + '.PT');
  P.setStr(pt, 'shape', 0, name.toLowerCase() + '.SH');
  P.setF(pt, 'emptyWt', e0 + 900); P.setF(pt, 'fuel', f0 + 3000); P.setF(pt, 'maxWt', m0 + 3900);
  fs.writeFileSync(path.join(out, name + '.PT'), P.serialize(pt), 'latin1');
  console.log(name, 'from', v.src, 'empty', e0, '->', e0 + 900, 'fuel', f0, '->', f0 + 3000, 'maxWt', m0, '->', m0 + 3900);
}
