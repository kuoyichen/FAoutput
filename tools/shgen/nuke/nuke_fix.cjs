// Fix Kuoyi's _NUKE6.LIB JTs to historical values and add AGM-86B ALCM.
// node tools/shgen/nuke/nuke_fix.cjs <unpacked NUKE6 dir> <repo JT dir> <out dir>
// Collateral radius (PROJ 88, word, max 32767) scaled by yield^(1/3), Mk-53 9 Mt = 32767.
const fs = require("fs"), path = require("path"), vm = require("vm");
const ctx = {}; ctx.globalThis = ctx;
for (const f of ["pt_core.js", "jt_core.js"]) vm.runInNewContext(fs.readFileSync(path.join(__dirname, "../..", f), "utf8"), ctx);
const P = ctx.PTCore, J = ctx.JTCore;
const [src, repoJT, out] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const R = mt => Math.min(32767, Math.round(32767 * Math.cbrt(mt / 9)));
const load = f => P.parse(fs.readFileSync(f, "latin1"));
function save(jt, name) {
  let t = P.serialize(jt).replace(/\r?\n/g, "\r\n");
  fs.writeFileSync(path.join(out, name), t, "latin1");
}
function names(jt, a, b, file) { J.setName(jt, 0, a); J.setName(jt, 1, b); J.setName(jt, 2, file); }
function set(jt, o) { for (const [k, v] of Object.entries(o)) J.setF(jt, k, v); }
const fixes = {
  "B43.JT":    { out: "B43.JT",    set: { year: 1961, collRadius: R(1) } },
  "B6120.JT":  { out: "B6120.JT",  set: { year: 1990, collRadius: R(0.08) } },
  "MK53.JT":   { out: "MK53.JT",   set: { year: 1962, collRadius: R(9) } },
  // SRAM: was 2S6.JT (clashes with repo 2S6.JT = R-37). Inertial, air-to-ground, Mach 3, 35-105 mi, W69 200 kt
  "2S6.JT":    { out: "SRAM.JT", names: ["AGM-69A", "AGM-69A SRAM", "SRAM.JT"],
                 set: { year: 1972, ordType: 20, guidance: 0, maxSpd: 1720, cornerSpd: 1720, finalSpd: 1720, rMax: 100, tMax: 100, collRadius: R(0.2) } },
  // ASMP: 1986, inertial, air-to-ground, Mach 2-3, 80-300 km, TN 81 300 kt
  "ASMP.JT":   { out: "ASMP.JT",
                 set: { year: 1986, ordType: 20, guidance: 0, maxSpd: 1720, cornerSpd: 1720, finalSpd: 1720, collRadius: R(0.3) } },
  // Blue Steel: 17,000 lb, ~150 km, Red Snow 1.1 Mt
  "BSTEEL.JT": { out: "BSTEEL.JT", set: { weight: 17000, rMax: 100, tMax: 100, collRadius: R(1.1) } },
};
for (const [f, x] of Object.entries(fixes)) {
  const jt = load(path.join(src, f));
  if (x.names) names(jt, ...x.names);
  set(jt, x.set); save(jt, x.out);
}
// AGM-86B ALCM from repo SSN9.JT (AGM-86C CALCM): 1982, 3,150 lb, Mach 0.73, inertial/TERCOM, W80 150 kt.
// Real range 1,500 mi is beyond the JT motor timer; keep SSN9's 600 mi.
{
  const jt = load(path.join(repoJT, "SSN9.JT"));
  names(jt, "AGM-86B", "AGM-86B ALCM", "ALCM.JT");
  set(jt, { year: 1982, weight: 3150, guidance: 0, maxSpd: 480, cornerSpd: 480, finalSpd: 480, fuelTime: 5175, removal: 11500,
            dmgPlane: 3000, dmgShip: 3000, dmgStruct: 3000, dmgArmor: 3000, dmgOther: 3000,
            explType: 30, crater: 10, explLand: 35, explWater: 34, collRadius: R(0.15), collPct: 100 });
  save(jt, "ALCM.JT");
}
