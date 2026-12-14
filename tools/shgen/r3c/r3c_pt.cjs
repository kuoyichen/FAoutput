// R3C.PT = PT/F51.PT re-pointed to the procedural Curtiss R3C-3 racing seaplane (thread "Build Curtiss R3C seaplane",
// 2026-12-08), with the racer's performance:
//  * names "R3C-3" / "Curtiss R3C-3" / "R3C.PT", shape "r3c.SH" (shadow kept), parked pitch 0 (rests level on the floats)
//  * cockpit eye at the pilot's head (s 3.2 m, 2.85 m above the float keel; origin s 1.8, z 1.5 -> up 13, fwd -14)
//  * 1G envelope: stall 117 fps (80 mph, the real landing speed range) at SL, 245 mph (359 fps) level max at SL
//    (R3C-2, Wikipedia), ceiling about 24,000 ft; other G blocks scaled like F6F (f6f5_pt.cjs)
//  * weights from the R3C-2 (2,135 lb empty + pilot, 2,738 lb gross); thrust 1,900 = the R3C-3's 700 hp Packard
//    2A-1500 on the F6F_19 calibration (2.7 units per hp); roll 120 deg/s, dive limit 300 mph
//  * R3C_2 (Kuoyi "推力不足"): F51's drop tanks (2 x F150.GAS) and LAU-10 rocket pods removed (a racer carries no
//    stores; they added ~3,000 lb by default and pushed the load % past 100, which raises Cd / G drag and cuts the
//    G and roll limits); max weight 3,730 (= full internal fuel is 30 % load, like the F-51's 34 %). Gun + sensor kept.
//  * then the slow-plane landing-feel rule (Kuoyi 2026-12-06): real stall kept, PLANE[31] = 0.3 x stall
//    (run ../env_land_feel.cjs OUT.PT OUT.PT slow afterwards)
// Usage: node r3c_pt.cjs PT/F51.PT OUT.PT
const fs = require('fs'), vm = require('vm'); const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/../../pt_core.js', 'utf8'), ctx); const P = ctx.PTCore;
const [src, out] = process.argv.slice(2);
const pt = P.parse(fs.readFileSync(src, 'latin1'));
const L = pt.lines;
const rep = (from, to) => { const i = L.findIndex(l => l.includes(from)); if (i < 0) throw new Error(from); L[i] = L[i].replace(from, to); };
rep('string "F-51D"', 'string "R3C-3"');
rep('string "F-  51D Mustang"', 'string "Curtiss R3C-3"');
rep('string "F51.PT"', 'string "R3C.PT"');
rep('string "f51.SH"', 'string "r3c.SH"');
P.set(pt, 'PLANE', 65, 0);
const eye = L.findIndex(l => /ptr hudName/.test(l));
L[eye - 2] = L[eye - 2].replace(/word -?\d+/, 'word 13'); L[eye - 1] = L[eye - 1].replace(/word -?\d+/, 'word -14');

const TOP = 24000;
const LOW = [[0, 117], [8000, 132], [15000, 152], [20000, 180], [23000, 225], [TOP, 290]];
const HIGH = [[0, 359], [5000, 362], [10000, 352], [15000, 334], [20000, 300], [23000, 262], [TOP, 290]];
const lerp = (T, h) => { if (h <= T[0][0]) return T[0][1]; for (let i = 1; i < T.length; i++) if (h <= T[i][0]) { const [a, va] = T[i - 1], [b, vb] = T[i]; return va + (vb - va) * (h - a) / (b - a); } return T[T.length - 1][1]; };
const HF = { 1: 1, 2: 1, 3: 1, 4: 0.98, 5: 0.96, 6: 0.93, 7: 0.9, '-1': 1, '-2': 0.95, '-3': 0.9 };
function env(n) {
  const k = n > 0 ? Math.sqrt(n) : (n < 0 ? 1.25 * Math.sqrt(-n) : 0.75);
  const lo = h => lerp(LOW, h) * k, hi = h => lerp(HIGH, h) * (HF[n] ?? 1);
  if (lo(0) > hi(0)) return null;
  let top = 0; for (let h = 0; h <= TOP; h += 50) if (lo(h) <= hi(h)) top = h;
  const alts = [0, 8000, 15000, 20000].filter(a => a < top - 1500);
  const pts = alts.map(a => [Math.round(lo(a)), a]);
  pts.push([Math.round((lo(top) + hi(top)) / 2), top]);
  [20000, 15000, 10000, 5000, 0].filter(a => a < top - 1500).forEach(a => pts.push([Math.round(hi(a)), a]));
  let si = alts.length + 1; pts.forEach((p, i) => { if (i > alts.length && p[0] >= pts[si][0]) si = i; });
  return { g: n, n: pts.length, altIdx: alts.length, spdIdx: si, pts };
}
P.envList(pt).forEach((e, gi) => {
  let v = (e.g >= -3 && e.g <= 7) ? env(e.g) : null;
  if (!v) v = { g: e.g, n: e.n, altIdx: -1, spdIdx: -1, pts: e.pts.map((_, k) => [0, k >= 1 && k < e.n && !(k === e.n - 1 && e.n >= 3) ? 1 : 0]) }; // not all 0 ft: FA.EXE div0 0x49D472, see tools/pt_envfix.py
  while (v.pts.length < 20) v.pts.push([0, 0]);
  P.setEnv(pt, gi, v);
  console.log(e.g, v.n, v.altIdx, v.spdIdx, JSON.stringify(v.pts.slice(0, v.altIdx < 0 ? 0 : v.n)));
});
const S = (k, v) => { P.setF(pt, k, v); console.log(k, '=', P.getF(pt, k)); };
S('vneSL', 300); S('vne36', 300);
S('thrMil', 1900); S('thrAB', 0);
S('emptyWt', 2310); S('fuel', 420); S('maxWt', 3730);
pt.hp = pt.hp.filter(h => !/\.GAS$|LAU10/i.test(h.type)); console.log('hardpoints', pt.hp.map(h => h.type + ' x' + h.qty).join(', '));
P.set(pt, 'PLANE', 18, -120); P.set(pt, 'PLANE', 19, 120);
P.set(pt, 'OBJ', 48, 22000);
fs.writeFileSync(out, P.serialize(pt), 'latin1');
console.log('wrote', out);
