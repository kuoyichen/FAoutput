// M33 performance (Kuoyi 2026-12-08 "調整 m33 空氣動力參數符合真實，也套用降落感"), applied to the delivered M33.PT
// (names / shape / eye from m33_pt.cjs kept). Real Macchi M.33 (Wikipedia): Curtiss D-12 450 hp, empty 975 kg
// (2,150 lb), gross 1,255 kg (2,767 lb), max 350 km/h (319 fps), stall 110 km/h (100 fps). Ceiling not published:
// about 20,000 ft assumed (a 1925 racer of this power). Same method as R3C_2 (../r3c/r3c_pt.cjs):
//  * 1G envelope stall 100 fps at SL -> 319 fps level max; other G blocks scaled (sqrt n)
//  * thrust 1,215 = 450 hp on the F6F_19 calibration (2.7 units per hp)
//  * F51's default drop tanks and LAU-10 pods removed (else ~520 % load = 2.6x drag, cut G / roll)
//  * empty 2,320 (+ pilot), fuel 440 (= gross), max weight 3,790 (full fuel = 30 % load, like R3C_2)
//  * roll 90 deg/s (flying boat), dive limit 230 kt, AI ceiling 19,000 ft
//  * then the slow-plane landing-feel rule: node ../env_land_feel.cjs OUT.PT OUT.PT slow  (PLANE[31] = 0.3 x stall)
// Usage: node m33_perf.cjs M33.PT OUT.PT
const fs = require('fs'), vm = require('vm'); const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/../../pt_core.js', 'utf8'), ctx); const P = ctx.PTCore;
const [src, out] = process.argv.slice(2);
const pt = P.parse(fs.readFileSync(src, 'latin1'));

const TOP = 20000;
const LOW = [[0, 100], [6000, 112], [12000, 130], [16000, 152], [19000, 195], [TOP, 245]];
const HIGH = [[0, 319], [5000, 321], [10000, 312], [15000, 292], [18000, 268], [TOP, 245]];
const lerp = (T, h) => { if (h <= T[0][0]) return T[0][1]; for (let i = 1; i < T.length; i++) if (h <= T[i][0]) { const [a, va] = T[i - 1], [b, vb] = T[i]; return va + (vb - va) * (h - a) / (b - a); } return T[T.length - 1][1]; };
const HF = { 1: 1, 2: 1, 3: 1, 4: 0.98, 5: 0.96, 6: 0.93, 7: 0.9, '-1': 1, '-2': 0.95, '-3': 0.9 };
function env(n) {
  const k = n > 0 ? Math.sqrt(n) : (n < 0 ? 1.25 * Math.sqrt(-n) : 0.75);
  const lo = h => lerp(LOW, h) * k, hi = h => lerp(HIGH, h) * (HF[n] ?? 1);
  if (lo(0) > hi(0)) return null;
  let top = 0; for (let h = 0; h <= TOP; h += 50) if (lo(h) <= hi(h)) top = h;
  const alts = [0, 6000, 12000, 16000].filter(a => a < top - 1500);
  const pts = alts.map(a => [Math.round(lo(a)), a]);
  pts.push([Math.round((lo(top) + hi(top)) / 2), top]);
  [18000, 15000, 10000, 5000, 0].filter(a => a < top - 1500).forEach(a => pts.push([Math.round(hi(a)), a]));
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
S('vneSL', 230); S('vne36', 230);
S('thrMil', 1215); S('thrAB', 0);
S('emptyWt', 2320); S('fuel', 440); S('maxWt', 3790);
pt.hp = pt.hp.filter(h => !/\.GAS$|LAU10/i.test(h.type)); console.log('hardpoints', pt.hp.map(h => h.type + ' x' + h.qty).join(', '));
P.set(pt, 'PLANE', 18, -90); P.set(pt, 'PLANE', 19, 90);
P.set(pt, 'OBJ', 48, 19000);
fs.writeFileSync(out, P.serialize(pt), 'latin1');
console.log('wrote', out);
