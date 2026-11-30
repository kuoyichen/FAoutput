// ASTOVL.PT (Kuoyi's F-35A PT, shape f35a.SH) -> F-35A performance (thread "改造 F-35A 外型", 2026-11-29).
// Sources: Lockheed Martin F-35A fact sheet / USAF F-35A fact sheet: empty 29,300 lb, internal fuel 18,250 lb,
// max take-off weight 70,000 lb class, F135-PW-100 ~28,000 lbf MIL / ~43,000 lbf AB, Mach 1.6, ceiling 50,000 ft, +9 g.
// FA flight model (skill/FA_flight_model.MD): top speed and ceiling come from the 1 G envelope, so every envelope
// point above 36,000 ft is pulled down: alt' = 36000 + (alt - 36000) * 14/24 (1 G top 60,000 -> 50,000 ft).
// Usage: node f35a_pt.cjs ASTOVL.PT OUT.PT
const fs = require('fs'); require('../../pt_core.js'); const C = globalThis.PTCore;
const [src, out] = process.argv.slice(2);
const pt = C.parse(fs.readFileSync(src, 'latin1'));
const show = k => C.getF(pt, k);
const before = {};
const NEW = { emptyWt: 29300, fuel: 18250, maxWt: 70000, thrMil: 28000, thrAB: 43000, maxAlt: 50000 };
for (const [k, v] of Object.entries(NEW)) { before[k] = show(k); C.setF(pt, k, v); }
C.envList(pt).forEach((e, gi) => {
  const pts = e.pts.map(([s, a], i) => i < e.n && a > 36000 ? [s, Math.round((36000 + (a - 36000) * 14 / 24) / 250) * 250] : [s, a]);
  C.setEnv(pt, gi, Object.assign({}, e, { pts }));
});
fs.writeFileSync(out, C.serialize(pt), 'latin1');
for (const k of Object.keys(NEW)) console.log(k, before[k], '->', show(k));
console.log('1G env', JSON.stringify(C.envList(C.parse(fs.readFileSync(out, 'latin1'))).find(e => e.g === 1).pts.slice(0, 11)));
