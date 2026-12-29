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
  // F-16XL (f16_xl.py / build_xl.sh): Wikipedia F-16XL: empty 22,000 lb, max takeoff 48,000 lb, internal fuel +82 %
  // over the F-16A (~12,700 lb ... use 11,300 usable), F110-GE-100 (XL-2 / F-16E proposal, 17,100 / 28,900 lbf).
  // Hardpoints moved under the cranked-arrow wing (= f16_stores.PT with XL=1), pods / gun / eye 14 forward (plug).
  F16XL: { n1: 'F-16XL', n2: 'F-16XL Cranked Arrow',         empty: 22000, fuel: 11300, real: 48000, eng: [17100, 28900],
           hp: { 4: [17, -7, 0], 5: [26, -7, -12], 6: [35, -5, -24], 7: [49, 1, -35], 9: [8, -10, 47], 10: [-11, 3, 45] },
           eyeFwd: 14,
           // F16XL_7 (Kuoyi 2026-12-29): mid wing pair = A-6 style six-pack Mk-82 dropped one at a time: MK82.JT x 12
           // (531 x 12 + 200 lb -> max weight 66; F16XL_6 had MK82AIR racks, weight 71 on hp4 / hp5); tip missile x 49, fwd -35 (F16XL_8: 3 back)
           // F16XL_9 (Kuoyi's own F16XL.PT 2026-12-29 "改成這種掛載"): centreline GBU-31 (GBU29.JT), inner GBU-10, mid MK82 x12,
           // outer AIM-9M, tip AIM-120; weights 22 / 22 / 66 / 6, pods 2
           maxWt: 52800, wt: { 3: 22, 4: 22, 5: 66, 6: 6, 9: 2 }, load: { 3: 'GBU29.JT', 4: 'GBU10.JT', 5: 'MK82.JT' }, qty: { 5: 12 } },
};
const base = P.parse(fs.readFileSync(src, 'latin1'));
const hpSum = P.getF(base, 'maxWt') - P.getF(base, 'emptyWt') - P.getF(base, 'fuel');
for (const [name, v] of Object.entries(V)) {
  const pt = P.parse(fs.readFileSync(src, 'latin1'));
  P.setStr(pt, 'ot_names', 0, v.n1); P.setStr(pt, 'ot_names', 1, v.n2); P.setStr(pt, 'ot_names', 2, name + '.PT');
  P.setStr(pt, 'shape', 0, name.toLowerCase() + '.SH');
  P.setF(pt, 'emptyWt', v.empty); P.setF(pt, 'fuel', v.fuel);
  let extra = 0;
  for (const [k, w] of Object.entries(v.wt || {})) { extra += (w - pt.hp[k].wt) * 100; pt.hp[k].wt = w; }
  for (const [k, t] of Object.entries(v.load || {})) pt.hp[k].type = t;
  for (const [k, q] of Object.entries(v.qty || {})) pt.hp[k].qty = q;
  P.setF(pt, 'maxWt', v.maxWt || Math.max(v.real, Math.ceil((v.empty + v.fuel + hpSum + extra) / 100) * 100));
  for (const [k, q] of Object.entries(v.hp || {})) [pt.hp[k].x, pt.hp[k].up, pt.hp[k].fwd] = q;
  if (v.eyeFwd) P.set(pt, 'OBJ', 62, +pt.fields.OBJ[62].raw + v.eyeFwd);
  P.setF(pt, 'thrMil', v.eng[0]); P.setF(pt, 'thrAB', v.eng[1]);
  fs.writeFileSync(path.join(out, name + '.PT'), P.serialize(pt), 'latin1');
  console.log(name, v.n2, 'empty', v.empty, 'fuel', v.fuel, 'maxWt', P.getF(pt, 'maxWt'));
}
