// node tools/ww2_guns.cjs [outDir=JT]  ->  WWII gun / cannon JTs, one consistent scale (Kuoyi 2026-12-11).
// Rule: a JT = N guns of ONE real type (file name GUNxN.JT). Each gun fires one projectile object per shot, so
//   burst (objects per shot) = N, ammo per shot = N x rounds per gun per shot; PT hardpoint qty = real total rounds.
// Scale per gun (anchor: repo T12_4.JT = factory "12.7mm x4" = 600 DPS -> one .50 M2 = 150 DPS):
//   weight of fire  W = rpm/60 x projectile mass (kg/s);  DPS per gun = 246 x W  (.50 M2: 0.61 kg/s -> 150)
//   damage per object (air) = DPS per gun / (shots per second);  ship/structure/armour/other scale with the template
//   shots per second = 4 / delay (delay in 1/4 s); ammo per shot per gun = round(rpm/60 x delay/4), at least 1
//   speed = 2.25 x muzzle velocity m/s (the convention every repo aircraft gun JT uses: T12_4 2000 = 887 m/s)
// Templates: machine guns copy T12_4.JT (bullet.SH, &hvygun.5K, its hit table); cannons copy 20MM_4.JT (tracer.SH,
// &fastgun.11K, its hit table). Only names, year, damage, ammo/burst/delay and speed change.
const fs = require("fs"), path = require("path"), vm = require("vm");
const ctx = {}; ctx.globalThis = ctx;
for (const f of ["pt_core.js", "jt_core.js"]) vm.runInNewContext(fs.readFileSync(path.join(__dirname, f), "utf8"), ctx);
const P = ctx.PTCore, J = ctx.JTCore, ROOT = path.join(__dirname, "..");
const OUT = path.resolve(process.argv[2] || path.join(ROOT, "JT"));
// gun: [file base, short name, long name, year, rpm, muzzle m/s, projectile g, cannon?, delay]
const GUNS = {
  MG17:  ["MG17",  "MG 17",      "MG 17 7.92mm",          1936, 1200, 755, 12.8, 0, 1],
  MG15:  ["MG15",  "MG 15",      "MG 15 7.92mm flexible",  1936, 1000, 755, 12.8, 0, 1],
  BR303: ["BR303", ".303",       "Browning .303 Mk II",    1937, 1150, 745, 11.3, 0, 1],
  M1919: ["M1919", ".30 cal",    "Browning .30 AN/M2",     1939, 1200, 850,  9.7, 0, 1],
  T97:   ["T97",   "Type 97",    "Type 97 7.7mm",          1937,  900, 745, 11.3, 0, 1],
  T92:   ["T92",   "Type 92",    "Type 92 7.7mm flexible", 1932,  600, 745, 11.3, 0, 1],
  SHKAS: ["SHKAS", "ShKAS",      "ShKAS 7.62mm",           1934, 1800, 825,  9.6, 0, 1],
  M2:    ["M2_50", ".50 cal",    "Browning .50 AN/M2",     1933,  800, 870, 46,   0, 1],
  MG131: ["MG131", "MG 131",     "MG 131 13mm",            1940,  900, 750, 34,   0, 1],
  UBS:   ["UBS",   "UBS",        "Berezin UBS 12.7mm",     1941, 1000, 860, 48,   0, 1],
  MG151: ["MG151", "MG 151/20",  "MG 151/20 20mm",         1941,  750, 785, 105,  1, 1],
  MGFF:  ["MGFF",  "MG FF/M",    "MG FF/M 20mm",           1940,  540, 700, 92,   1, 1],
  HISP:  ["HISP",  "Hispano",    "Hispano 20mm",           1940,  600, 880, 130,  1, 1],
  T99:   ["T99",   "Type 99",    "Type 99-1 20mm",         1939,  520, 600, 128,  1, 1],
  MK108: ["MK108", "MK 108",     "MK 108 30mm",            1943,  650, 540, 330,  1, 1],
  M4:    ["M4_37", "M4 37mm",    "M4 37mm cannon",         1941,  150, 610, 608,  1, 2],
  SHVAK: ["SHVAK", "ShVAK",      "ShVAK 20mm",             1941,  800, 790,  96,  1, 1],
  VYA23: ["VYA23", "VYa-23",     "VYa-23 23mm",            1941,  600, 905, 200,  1, 1],
  HO103: ["HO103", "Ho-103",     "Ho-103 12.7mm",          1941,  900, 780,  36,  0, 1],
  HO5:   ["HO5",   "Ho-5",       "Ho-5 20mm",              1943,  750, 735,  79,  1, 1],
  HO203: ["HO203", "Ho-203",     "Ho-203 37mm",            1944,  130, 570, 475,  1, 2],
  T992:  ["T992",  "Type 99-2",  "Type 99-2 20mm",         1942,  500, 750, 128,  1, 1],
  T5:    ["T5_30", "Type 5",     "Type 5 30mm",            1945,  350, 750, 345,  1, 1],
  MG81:  ["MG81",  "MG 81",      "MG 81 7.92mm",           1940, 1500, 790, 12.8, 0, 1],
  MK103: ["MK103", "MK 103",     "MK 103 30mm",            1944,  420, 860, 330,  1, 1],
};
// every gun group the WWII PTs use (gun key, count)
const SETS = [["MG17",2],["MG17",4],["MG15",1],["BR303",2],["BR303",4],["BR303",6],["BR303",8],["BR303",12,"BR3X12"],["M1919",1],["M1919",2],["T97",2],["T92",1],
  ["SHKAS",2],["M2",1],["M2",2],["M2",4],["M2",6],["M2",8],["MG131",1],["MG131",2],["UBS",1],
  ["MG151",1],["MG151",2],["MG151",4],["MGFF",1],["MGFF",2],["HISP",1],["HISP",2],["HISP",4],["T99",1],["T99",2],["MK108",2],["MK108",4],["M4",1],
  ["SHVAK",1],["SHVAK",2],["VYA23",2],["UBS",2],
  ["HO103",2],["HO103",4],["HO5",2],["HO203",1],["T992",2],["T992",4],["T5",4],["MG81",1],["MG81",2],["MK103",1]];
const K = 150 / (800 / 60 * 0.046);           // DPS per kg/s (.50 M2 = 150)
const tpl = { 0: fs.readFileSync(path.join(ROOT, "JT", "T12_4.JT"), "latin1"), 1: fs.readFileSync(path.join(ROOT, "JT", "20MM_4.JT"), "latin1") };
const rows = [];
function make(key, n, fname) {
  const [base, sn, ln, yr, rpm, ms, g, can, delay] = GUNS[key];
  // Kuoyi 2026-12-15 (BR303X12 crashed the loadout screen): the loadout pic "$<base>.PIC" must fit FA's 13-byte name
  // field with its NUL -> JT base <= 7 chars
  const file = fname ? fname + ".JT" : `${base}X${n}.JT`; if (file.length > 10) throw new Error("JT base > 7 chars: " + file);
  const jt = P.parse(tpl[can]), gt = k => J.getF(jt, k);
  const sps = 4 / delay, dps = K * rpm / 60 * g / 1000, dmg = Math.max(1, Math.round(dps / sps));
  const per = Math.max(1, Math.round(rpm / 60 / sps)), r = dmg / gt("dmgPlane");
  J.setName(jt, 0, n > 1 ? `${sn} x${n}` : sn); J.setName(jt, 1, n > 1 ? `${ln} x${n}` : ln); J.setName(jt, 2, file);
  J.setF(jt, "year", yr);
  for (const k of ["dmgShip", "dmgStruct", "dmgArmor", "dmgOther"]) J.setF(jt, k, Math.max(1, Math.round(gt(k) * r)));
  J.setF(jt, "dmgPlane", dmg);
  J.setF(jt, "perRound", per * n); J.setF(jt, "burst", n); J.setF(jt, "delay", delay);
  const v = Math.round(2.25 * ms); J.setF(jt, "initSpd", v); J.setF(jt, "finalSpd", v);
  fs.writeFileSync(path.join(OUT, file), P.serialize(jt), "latin1");
  rows.push(`| ${file} | ${ln}${n > 1 ? " x" + n : ""} | ${yr} | ${rpm} | ${ms} | ${g} | ${dps.toFixed(0)} | ${dmg} | ${per * n} | ${n} | ${delay} | ${v} | ${Math.round(dps * n)} |`);
}
for (const [k, n, f] of SETS) make(k, n, f);
console.log("| JT | Guns | Year | rpm/gun | m/s | g | DPS/gun | Dmg/hit | Ammo/shot | Objects/shot | Delay ¼s | Speed | DPS total |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|\n" + rows.join("\n"));
