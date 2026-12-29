// F16X.PT = CCV PT (Kuoyi 2026-12-29 "PT機動性要增強"): YF-16 CCV from his final PT/F16C.PT, same loadout / landing feel, with
//   - intake pods hardpoint (hp9) emptied (the CCV canards sit there; slot kept so the SH station numbers stay),
//   - CCV direct force control: side velocity accel 7 -> 28 (flat turns), vertical 73 -> 110 (direct lift),
//     rudder yaw +-4 -> +-8 deg/s (acc 4 -> 8, decel 9 -> 12),
//   - relaxed stability: roll rate 270 -> 330 deg/s (accel 362 -> 543, decel 724 -> 905), G onset / offset 9 -> 13 G/s,
//     AI bank rate 90 -> 110,
//   - 2..9 G envelope blocks: low-speed side (up to the ceiling point) 12 % slower = each G reached at lower speed.
//     -4..1 G blocks unchanged (1 G block = stall / touchdown speed: landing feel of his F16C kept). gMin/gMax unchanged.
//   - thrust +8 % (mil 17687 -> 19102, AB 28984 -> 31303).
// usage: node f16ccv_pt.cjs PT/F16C.PT OUT.PT
const fs = require('fs'), path = require('path');
function L(f) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(f, "utf8"))(m, m.exports, require, {}); return m.exports; }
const P = L(path.join(__dirname, '../../pt_core.js'));
const [, , src, out] = process.argv;
const pt = P.parse(fs.readFileSync(src, 'latin1'));
// Kuoyi 2026-12-29 23:35: the CCV PT replaces the JKP's F16X.PT (factory AFTI on fsx.SH) and keeps its names
P.setStr(pt, 'ot_names', 0, 'F-16A'); P.setStr(pt, 'ot_names', 1, 'F-16A Falcon AFTI'); P.setStr(pt, 'ot_names', 2, 'F16X.PT');
P.setStr(pt, 'shape', 0, 'f16ccv.SH');
const S = (k, v) => { console.log('PLANE[' + k + ']', P.get(pt, 'PLANE', k), '->', v); P.set(pt, 'PLANE', k, v); };
S(12, 28); S(13, 28); S(16, 110); S(17, 110);
S(18, -330); S(19, 330); S(20, 543); S(21, 905);
S(24, 13); S(25, 13);
for (const [k, v] of [['rudMinYaw', -8], ['rudMaxYaw', 8], ['rudYawAcc', 8], ['rudYawDacc', 12], ['bankRate', 110],
                      ['thrMil', Math.round(P.getF(pt, 'thrMil') * 1.08)], ['thrAB', Math.round(P.getF(pt, 'thrAB') * 1.08)]]) {
  console.log(k, P.getF(pt, k), '->', v); P.setF(pt, k, v);
}
P.envList(pt).forEach((e, gi) => {
  if (e.g < 2) return;
  const pts = e.pts.map((p, i) => i <= e.altIdx && i < e.n ? [Math.round(p[0] * 0.88), p[1]] : p);
  console.log('G', e.g, 'min speed', e.pts[0][0], '->', pts[0][0]);
  P.setEnv(pt, gi, Object.assign({}, e, { pts }));
});
let t = P.serialize(pt);
const re = /(;-------- hardpoint 9\r?\n(?:.*\r?\n){8})\tptr defaultTypeName9(\r?\n)    byte \d+(\r?\n)    word \d+/;
if (!re.test(t)) throw new Error('hp9 layout');
t = t.replace(re, (m, a, b, c) => a + '\tdword 0' + b + '    byte 0' + c + '    word 0');
fs.writeFileSync(out, t, 'latin1');
console.log('->', out);
