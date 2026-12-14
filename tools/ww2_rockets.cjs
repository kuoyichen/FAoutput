// node tools/ww2_rockets.cjs [outDir=JT]  ->  WWII rocket JTs with REAL per-rocket weight (Kuoyi 2026-12-14).
// Why: the WWII PTs used modern pod JTs (LAU10 503 lb, B8 851 lb, B13 304 lb) as rocket stand-ins; FA counts the JT
// weight x hardpoint qty, so I16 (6 x B8) weighed 5,296 lb over its max take-off weight.
// One JT = ONE rocket (podQty 1), PT hardpoint qty = number of rockets.  Template = repo LAU10.JT (rocket pod type,
// fired like the stock pods); names, year, weight, speed, range and damage change.
// Short names start with "S-" on purpose: ww2auto store_x86 draws a store as rocket pod / rail rockets only when the
// short name starts with "LAU-" or "S-" (everything else = bomb), so the built SHs keep drawing them.
// Loadout-screen picture: FA shows $<JT base>.PIC; we borrow the factory $LAU10.PIC (ww2_loadout_pics.py).
const fs = require("fs"), path = require("path"), vm = require("vm");
const ctx = {}; ctx.globalThis = ctx;
for (const f of ["pt_core.js", "jt_core.js"]) vm.runInNewContext(fs.readFileSync(path.join(__dirname, f), "utf8"), ctx);
const P = ctx.PTCore, J = ctx.JTCore, ROOT = path.join(__dirname, "..");
const OUT = path.resolve(process.argv[2] || path.join(ROOT, "JT"));
// [file, short, long, year, weight lb, speed fps, range nm, damage scale vs Zuni (LAU10)]
//   HVAR 5 in: 140 lb, 1,375 ft/s, 45 lb warhead (~Zuni).  RP-3: 60 lb HE head, 104 lb total, ~1,600 ft/s.
//   RS-82: 6.8 kg (15 lb), 340 m/s, 0.36 kg HE.  R4M Orkan: 3.85 kg (8 lb), 525 m/s, 0.52 kg hexogen (anti-bomber).
const R = [
  ["HVAR", "S-HVAR", "HVAR 5-inch rocket",  1944, 140, 1375, 4.0, 1.0],
  ["RP3",  "S-RP3",  "RP-3 60 lb rocket",   1942, 104, 1600, 3.0, 1.3],
  ["RS82", "S-RS82", "RS-82 rocket",        1937,  15, 1115, 3.0, 0.3],
  ["R4M",  "S-R4M",  "R4M Orkan rocket",    1945,   8, 1722, 2.0, 0.5],
];
const tpl = fs.readFileSync(path.join(ROOT, "JT", "LAU10.JT"), "latin1");
for (const [file, sn, ln, year, wt, spd, rng, dk] of R) {
  const jt = P.parse(tpl);
  const set = (k, v) => J.setF(jt, k, v);
  set("year", year); set("weight", wt); set("podQty", 1);
  for (const k of ["dmgPlane", "dmgShip", "dmgStruct", "dmgArmor", "dmgOther"]) set(k, Math.max(5, Math.round(J.getF(jt, k) * dk)));
  set("maxSpd", spd / J.KTS); set("cornerSpd", spd / J.KTS);   // jt_core shows these in kts (stored fps) set("finalSpd", spd);
  set("rMax", rng); set("tMax", rng);
  let s = P.serialize(jt);
  s = s.split('"LAU-10 Zuni"').join('"' + ln + '"').split('"LAU-10"').join('"' + sn + '"').split('"LAU10.JT"').join('"' + file + '.JT"');
  fs.writeFileSync(path.join(OUT, file + ".JT"), s, "latin1");
  console.log(`${file}.JT  ${sn} / ${ln}: ${wt} lb, ${spd} fps, ${rng} nm, damage x${dk}`);
}
