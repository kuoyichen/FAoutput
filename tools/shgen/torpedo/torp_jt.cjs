// 二戰直航魚雷 JT（從 JT/MK46.JT 改）。用法：node torp_jt.cjs OUTDIR [VER]
//  MK14.JT  潛艇用：當「砲」發射（PROJ0 bit7）。FA 0x4C24B0：砲 + 掛點有旋轉範圍 → 瞄準提前量點（0x4C0710），
//           角度限制在掛點範圍內；NT 掛點俯仰範圍給 1（≈0°）→ 水平直線跑，沒有重力（bit2 不設）、沒有導引。
//  hp 25（同 AIM54C；MK46/舊版 = 0 → 目視點選鎖不到，Kuoyi 2026-12-11 SUB3 測試）。
//  兩者 OBJ flags = $37（同 AIM54C：可碰撞、雷達可見、可鎖定；Kuoyi 2026-12-11 要能像鳳凰飛彈一樣目視鎖定魚雷）。
//  MK13.JT  魚雷機用：MK46 的投放 + 低空巡航（8 呎），轉彎率只剩 2°/s、IR 視角 ±10° → 幾乎直線，要自己對準。
const fs = require("fs"), path = require("path");
const load = require("./fa_umd.cjs"), P = load("pt_core.js"), J = load("jt_core.js");
const SRC = path.join(__dirname, "..", "..", "..", "JT", "MK46.JT");
const out = process.argv[2] || "/tmp/torp", ver = process.argv[3] || "1";
function make(name, desc, vals, raw) {
  const jt = P.parse(fs.readFileSync(SRC, "latin1"));
  for (const [k, v] of Object.entries(vals)) J.setF(jt, k, v);
  for (const [sec, k, r] of raw || []) if (!J.setRaw(jt, sec, k, r)) throw new Error("raw " + sec + k);
  J.setName(jt, 0, name.replace(".JT", "").replace("MK", "Mk-")); J.setName(jt, 1, desc); J.setName(jt, 2, name);
  P.setStr(jt, "shape", 0, "torp.SH");
  for (const k in vals) { const g = J.getF(jt, k); if (Math.abs(g - vals[k]) > 0.02 * Math.abs(vals[k]) + 0.02) throw new Error(name + " " + k + " " + g + " != " + vals[k]); }
  const txt = P.serialize ? P.serialize(jt) : jt.lines.join("\r\n");
  fs.mkdirSync(out, { recursive: true });
  const base = name.replace(".JT", "");
  for (const nm of [base + "_" + ver + ".JT", name]) fs.writeFileSync(path.join(out, nm), txt, "latin1");
  console.log(name, "ok", Object.fromEntries(Object.keys(vals).map(k => [k, J.getF(jt, k)])));
}
// Mk 14（Gato/Balao）：46 節、4.1 km（高速設定）、TNT 292 kg
make("MK14.JT", "Mk-14 Torpedo (WWII)", {
  objFlags: 0x37, hp: 25, flags: 0x260C0, guidance: 0, ordType: 4, year: 1931, weight: 3280,
  minSpd: 0, cornerSpd: 46, maxSpd: 46, initSpd: 46, finalSpd: 46, ignition: 0, fuelTime: 2400, removal: 2400,
  turnPow: 0, turnUnpow: 0, rMin: 0.2, rMax: 2.4, tMin: 0.2, tMax: 2.4, rMaxAlt: 0.01, tMaxAlt: 0.01, rFovH: 90, tFovH: 90,
  dmgShip: 1400, dmgPlane: 0, dmgStruct: 600, dmgArmor: 600, dmgOther: 600, perRound: 1, reload: 120,
  hit0: 100, hit25: 100, hit50: 100, hit100: 100, collRadius: 300, collPct: 80
});
// Mk 13（TBF Avenger 等）：33 節、5.7 km、TNT 270 kg
make("MK13.JT", "Mk-13 Aerial Torpedo (WWII)", {
  objFlags: 0x37, hp: 25, year: 1935, weight: 2216, minSpd: 0, cornerSpd: 33, maxSpd: 33, finalSpd: 33,
  turnPow: 2, turnUnpow: 2, rFovH: 10, tFovH: 10, rMin: 0.3, rMax: 3, tMin: 0.3, tMax: 3, rMaxAlt: 0.01, tMaxAlt: 0.01, fuelTime: 3500, removal: 3500,
  dmgShip: 1300, dmgPlane: 0, dmgStruct: 600, dmgArmor: 600, dmgOther: 600, collRadius: 300, collPct: 80
});

// MK46.JT（原廠，SBD/魚雷機用）：只換外型 stars.SH → torp.SH（投下後看得到雷身，入水後拖航跡），可鎖定。導引不動。
{
  const jt = P.parse(fs.readFileSync(SRC, "latin1"));
  J.setF(jt, "objFlags", 0x37); J.setF(jt, "hp", 25);
  P.setStr(jt, "shape", 0, "torp.SH");
  const txt = P.serialize ? P.serialize(jt) : jt.lines.join("\r\n");
  for (const nm of ["MK46_" + ver + ".JT", "MK46.JT"]) fs.writeFileSync(path.join(out, nm), txt, "latin1");
  console.log("MK46.JT ok", J.getF(jt, "hp"), J.getF(jt, "objFlags"));
}
