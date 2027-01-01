// ww2_pt.cjs: real-aircraft PT for a ww2auto build (Kuoyi 2026-12-11: research the real size, weapons, weights,
// power, ceiling, performance and aerodynamics and put them straight into the PT).
//   node ww2_pt.cjs SPEC.json BASE.PT OUT.PT
// SPEC.json: { names:[short,long], file:"X.PT", shape:"x.SH", year, eye:[up,fwd] (units), eyeX (units, optional: off-centre cockpit), groundPitch (deg),
//   emptyWt, fuel, maxWt (lb; emptyWt = empty + crew, oil, ammo), stdWt (lb, typical take-off for the climb fit),
//   stall (fps, 1 G clean at 0 ft), level:[[alt ft, fps]...] real level top speeds, climb (ft/min at SL),
//   ceiling (ft), dive (fps, SL dive limit; sets Cd = level / dive), gLim (top G block used), roll (deg/s),
//   gDrag, engines, hardpoints:[{flags,x,up,fwd,type,wt,qty,loc}], vne:[SL kt, 36k kt], hp (hit points, optional),
//   cls (optional) }
// FA model (skill/FA_flight_model.MD): level top speed = r x Vmax(alt) with r = 1 / (0.5 + Cd/512) (independent of
// thrust); best climb ~ Vmax * Thr / W * r / 4 -> Thr from the real climb at stdWt.  Vmax(alt) = 1 G envelope max =
// level(alt) / r, capped at 0.82 Mach.  Stall edge Vs / sqrt(sigma).  Landing feel: slow-plane rule PLANE[31] = 0.3 Vs.
const fs = require('fs'), vm = require('vm'); const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/../../pt_core.js', 'utf8'), ctx); const P = ctx.PTCore;
const [specF, baseF, outF] = process.argv.slice(2);
const S = JSON.parse(fs.readFileSync(specF, 'utf8'));
const pt = P.parse(fs.readFileSync(baseF, 'latin1'));
const L = pt.lines;
// ---- names (label strings)
const lab = n => pt.labels[n] ? n : null;
const setS = (from, to) => { const i = L.findIndex(l => l.includes('string "' + from + '"')); if (i >= 0) L[i] = L[i].replace('"' + from + '"', '"' + to + '"'); else console.log('no string', from); };
const strs = L.map((l, i) => [i, (/string "([^"]*)"/.exec(l) || [])[1]]).filter(x => x[1] !== undefined);
// first three strings = short name, long name, PT file; the .SH string that is not *_s.SH = shape
if (S.names[0].length > 14) throw new Error('short name "' + S.names[0] + '" > 14 chars: FA.EXE radio call strcpy into a 16-byte buffer (0x48E190) crashes (N1K, YAMATO1 2027-01-01)');
setS(strs[0][1], S.names[0]); setS(strs[1][1], S.names[1]); setS(strs[2][1], S.file);
const shp = strs.find(x => /\.SH$/i.test(x[1]) && !/_s\.SH$/i.test(x[1])); setS(shp[1], S.shape);
// own shadow NAME_s.SH (shadow_sh.py, Kuoyi 2026-12-11) instead of the base PT's borrowed stock shadow
const shd = strs.find(x => /_s\.SH$/i.test(x[1]));
if (shd && S.shadow !== false) setS(shd[1], S.shadow || S.shape.replace(/\.SH$/i, '').toLowerCase() + '_s.SH');
// keepFlight (Kuoyi 2026-12-21 YF-23 rebuild): a jet whose base PT already carries the tuned flight model, cockpit
// and HUD (F23 <- F22 family): only names, shape, shadow, eye, ground pitch, carrier flags and hardpoints change.
if (S.keepFlight) {
  const PL0 = (i, v) => P.set(pt, 'PLANE', i, v);
  const pf = P.get(pt, 'PLANE', 0); PL0(0, S.carrier ? (pf | 0x42) : (pf & ~0x42));
  if (S.groundPitch != null) PL0(65, S.groundPitch);
  if (S.year) P.setF(pt, 'year', S.year);
  if (S.eye) {
    const eye = L.findIndex(l => /ptr hudName/.test(l));
    L[eye - 2] = L[eye - 2].replace(/word -?\d+/, 'word ' + S.eye[0]); L[eye - 1] = L[eye - 1].replace(/word -?\d+/, 'word ' + S.eye[1]);
  }
  if (S.hardpoints) pt.hp = S.hardpoints.map(h => ({ flags: parseInt(h.flags, 16), x: h.x, up: h.up, fwd: h.fwd, slewH: 0, slewP: 0,
    limH: 0, limP: 0, type: h.type || '', wt: h.wt || 0, qty: h.qty || 0, loc: h.loc || 0, _orig: -1 }));
  fs.writeFileSync(outF, P.serialize(pt), 'latin1');
  console.log(`wrote ${outF}: flight model kept from ${baseF}`);
  process.exit(0);
}
// ---- weights, engine
const F = (k, v) => { P.setF(pt, k, v); };
const PL = (i, v) => P.set(pt, 'PLANE', i, v);
F('emptyWt', S.emptyWt); F('fuel', S.fuel); F('maxWt', S.maxWt); F('engines', S.engines || 1);
if (S.year) F('year', S.year);
if (S.hp) F('hp', S.hp);
// ---- envelopes
const rho = h => Math.pow(1 - 6.8756e-6 * Math.min(h, 36089), 4.2559) * (h > 36089 ? Math.exp(-(h - 36089) / 20806) : 1);
const sound = h => h < 36089 ? 1116.4 * Math.sqrt(1 - 6.8756e-6 * h) : 968.1;
const lerp = (T, h) => { if (h <= T[0][0]) return T[0][1]; for (let i = 1; i < T.length; i++) if (h <= T[i][0]) { const [a, va] = T[i - 1], [b, vb] = T[i]; return va + (vb - va) * (h - a) / (b - a); } return T[T.length - 1][1]; };
const lvl0 = lerp(S.level, 0);
const r = Math.min(S.rMax || 0.85, lvl0 / S.dive);     // jets (F86F): rMax / machCap in the json
const Cd = Math.round(512 * (1 / r - 0.5));
const TOP = S.ceiling;
const LOWf = h => S.stall / Math.sqrt(rho(h));
const HIGHf = h => Math.min(lerp(S.level, h) / r, (S.machCap || 0.82) * sound(h));
// stall and max meet at the ceiling: pull HIGH down near the top
const top1 = h => { const lo = LOWf(h), hi = HIGHf(h), k = Math.max(0, (h - (TOP - 6000)) / 6000); return [lo, hi - (hi - lo) * Math.pow(k, 1.5)]; };
const gl = P.get(pt, 'PLANE', 2), gh = P.get(pt, 'PLANE', 3);
const gLim = S.gLim || gh;
const HF = n => n <= 1 ? (n < -1 ? 0.9 : 1) : Math.max(0.55, 1 - (n - 3) * 0.05);
const ALTS = [0, 5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000, 45000];
function env(n) {
  const k = n > 0 ? Math.sqrt(n) : (n < 0 ? 1.25 * Math.sqrt(-n) : 0.75);
  const lo = h => top1(h)[0] * k, hi = h => top1(h)[1] * HF(n);
  let top = 0; for (let h = 0; h <= TOP; h += 50) if (lo(h) <= hi(h)) top = h;
  if (lo(0) > hi(0) - 20) return null;
  const alts = ALTS.filter(a => a < top - 1500);
  // FA envelope blocks from the base PT hold 20 points; a 21st (2 x 10 alts + peak, ceiling >= 46,500 ft) was silently
  // dropped = max speed 0 at 0 ft -> the plane can't fly (Kuoyi 2026-12-15 HO229). Keep 2 * alts + 1 <= 20.
  while (2 * alts.length + 1 > 20) alts.splice(alts.length - 2, 1);
  const pts = alts.map(a => [Math.round(lo(a)), a]); pts.push([Math.round((lo(top) + hi(top)) / 2), top]);
  alts.slice().reverse().forEach(a => pts.push([Math.round(hi(a)), a]));
  return { g: n, n: pts.length, altIdx: alts.length, spdIdx: pts.length - 1, pts };
}
P.envList(pt).forEach((e, gi) => {
  let v = (e.g >= -3 && e.g <= gLim) ? env(e.g) : null;
  // G the plane can't pull: dummy block. Altitudes 0,1,..,1,0 (not all 0): FA.EXE 0x49D440 divides by the
  // segment height, and an all-0-ft block crashes it (c0000094 at 0x49D472) at 0 ft (A5M4 dump 2026-12-14).
  if (!v) v = { g: e.g, n: e.n, altIdx: -1, spdIdx: -1, pts: e.pts.map((_, k) => [0, k >= 1 && k < e.n && !(k === e.n - 1 && e.n >= 3) ? 1 : 0]) };
  while (v.pts.length < 20) v.pts.push([0, 0]);
  P.setEnv(pt, gi, v); if (e.g === 1) console.log('G1', JSON.stringify(v.pts.slice(0, v.n)));
});
// ---- thrust from the real climb (best climb at r/2 Vmax: rate = Vmax * Thr / W * r / 4)
const Vmax0 = HIGHf(0);
const climb = S.climb / 60;
// thrK (Kuoyi 2026-12-14 "飛不起來"): FA only gives full 1 G lift at Vs + min(Vs,146) fps (~2 x stall, 0x47C980) and
// thrust falls with V, so the real-climb thrust leaves heavy low-power types stuck on the runway.  thrK scales the
// thrust (top speed does not change: FA level speed = r x Vmax, independent of thrust) so a full-fuel, default-load
// take-off lifts off within ~30 s (/tmp-free check: tools/shgen/ww2auto/takeoff_sim.cjs).
const Thr = Math.round(climb * S.stdWt * 4 / (Vmax0 * r) * (S.thrK || 1));
F('thrMil', Thr); F('thrAB', 0);
PL(83, Cd); PL(84, S.gDrag || 50);
// fixed landing gear (Kuoyi 2026-12-11, A5M4): PLANE[88] = gear-down drag; 0 makes FA ignore the G key and keep the
// gear down from every start (0x451c9d / 0x451953), like the stock helicopters and the blimp
if (S.fixedGear) PL(88, 0);
// carrier aircraft (Kuoyi 2026-12-11, SBD/TBF): PLANE[0] planeFlags bit 1 = arrestor hook, bit 6 = can take off /
// land on ships (pt_core.js).  Land-based types get both cleared (the BF109F4 base PT has them set).
{ const pf = P.get(pt, 'PLANE', 0); PL(0, S.carrier ? (pf | 0x42) : (pf & ~0x42)); }
PL(18, -(S.roll || 90)); PL(19, S.roll || 90);
if (S.vne) { F('vneSL', S.vne[0]); F('vne36', S.vne[1]); }
// Kuoyi 2026-12-17 (B26M broke up in level flight): vneSL (fps) must stay >= 1.12 x the fastest level speed
{ const mx = Math.max(...S.level.map(l => l[1])), v4 = P.get(pt, 'PLANE', 4), v5 = P.get(pt, 'PLANE', 5);
  if (v4 < 1.12 * mx) { const n4 = Math.ceil(mx * 1.12 / 5) * 5; PL(4, n4); PL(5, Math.max(v5, n4 + (v5 - v4)));
    console.error('vne raised', v4, '->', n4, 'fps (max level', mx, 'fps)'); } }
PL(31, Math.round(0.3 * S.stall));     // slow-plane landing feel (FA_flight_model.MD 10.3)
if (S.groundPitch != null) PL(65, S.groundPitch);
PL(93, S.ldG ?? 20); PL(94, S.ldRoll ?? 20); PL(91, 20);
// ---- cockpit eye
if (S.eye) {
  const eye = L.findIndex(l => /ptr hudName/.test(l));
  L[eye - 2] = L[eye - 2].replace(/word -?\d+/, 'word ' + S.eye[0]); L[eye - 1] = L[eye - 1].replace(/word -?\d+/, 'word ' + S.eye[1]);
  if (S.eyeX != null) L[eye - 3] = L[eye - 3].replace(/word -?\d+/, 'word ' + S.eyeX);   // Kuoyi 2026-12-18 F-82: pilot in the LEFT fuselage
}
if (S.maxAlt) F('maxAlt', S.maxAlt); else F('maxAlt', S.ceiling);
// ---- hardpoints
if (S.hardpoints) {
  pt.hp = S.hardpoints.map((h, k) => ({ flags: parseInt(h.flags, 16), x: h.x, up: h.up, fwd: h.fwd, slewH: h.slewH || 0, slewP: h.slewP || 0,
    limH: h.limH || 0, limP: h.limP || 0, type: h.type || '', wt: h.wt || 0, qty: h.qty || 0, loc: h.loc || 0, _orig: -1 }));
}
fs.writeFileSync(outF, P.serialize(pt), 'latin1');
const lv = S.level.map(([a, v]) => `${a}ft ${Math.round(r * HIGHf(a) / 1.6878)}kt (real ${Math.round(v / 1.6878)})`).join(', ');
console.log(`wrote ${outF}: Cd ${Cd} (level = ${r.toFixed(3)} Vmax), thrust ${Thr} lb, Vmax SL ${Math.round(Vmax0)} fps, ` +
  `stall ${S.stall} fps (${Math.round(S.stall / 1.6878)} kt), PLANE[31] ${Math.round(0.3 * S.stall)}; FA level speeds: ${lv}`);
