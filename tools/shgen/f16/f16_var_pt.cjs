// F-16 variant PTs from Kuoyi's F16C.PT (same hardpoints / loadout / envelope): names, shape, weights, fuel, engine.
// Sources (2026-12-29 web): CFT set 440-450 US gal = ~3,000 lb fuel, 900 lb empty (defense-update, Wikipedia F-16 variants);
// two-seaters carry ~1,100 lb less internal fuel (F-16B brochure); Block 52 = F100-PW-229 (17,800 / 29,160 lbf).
// maxWt = max(real, empty + fuel + hardpoint limits) (PT Editor auto-weight rule).
// usage: node f16_var_pt.cjs F16C.PT OUTDIR
const fs = require('fs'), path = require('path');
function L(f) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(f, "utf8"))(m, m.exports, require, {}); return m.exports; }
const P = L(path.join(__dirname, '../../pt_core.js'));
const [, , src, out] = process.argv;
const V = {
  F16D:  { n1: 'F-16D',  n2: 'F-16D Falcon Blk 52',          empty: 19600, fuel: 5785, real: 42300, eng: [17800, 29160] },
  F16CC: { n1: 'F-16C+', n2: 'F-16C Falcon Blk 52+ CFT',     empty: 19450, fuel: 9846, real: 46000, eng: [17800, 29160] },
  F16DC: { n1: 'F-16D+', n2: 'F-16D Falcon Blk 52+ CFT',     empty: 20500, fuel: 8785, real: 46000, eng: [17800, 29160] },
  F16I:  { n1: 'F-16I',  n2: 'F-16I Sufa',                   empty: 21600, fuel: 8785, real: 48000, eng: [17800, 29160] },
};
const base = P.parse(fs.readFileSync(src, 'latin1'));
const hpSum = P.getF(base, 'maxWt') - P.getF(base, 'emptyWt') - P.getF(base, 'fuel');
for (const [name, v] of Object.entries(V)) {
  const pt = P.parse(fs.readFileSync(src, 'latin1'));
  P.setStr(pt, 'ot_names', 0, v.n1); P.setStr(pt, 'ot_names', 1, v.n2); P.setStr(pt, 'ot_names', 2, name + '.PT');
  P.setStr(pt, 'shape', 0, name.toLowerCase() + '.SH');
  P.setF(pt, 'emptyWt', v.empty); P.setF(pt, 'fuel', v.fuel);
  P.setF(pt, 'maxWt', Math.max(v.real, Math.ceil((v.empty + v.fuel + hpSum) / 100) * 100));
  P.setF(pt, 'thrMil', v.eng[0]); P.setF(pt, 'thrAB', v.eng[1]);
  fs.writeFileSync(path.join(out, name + '.PT'), P.serialize(pt), 'latin1');
  console.log(name, v.n2, 'empty', v.empty, 'fuel', v.fuel, 'maxWt', P.getF(pt, 'maxWt'));
}
