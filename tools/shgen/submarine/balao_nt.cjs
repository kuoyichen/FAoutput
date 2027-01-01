// BALAO.NT：美國 Balao 級潛艇（USS Archerfish），從 NT/OSCAR.NT 改。用法：node balao_nt.cjs OUTDIR [VER]
// 掛點（世界單位 x、上、前；SH 單位 × 4）：
//  0 MK14 艏魚雷管 主武器 $8：上 8（= TORP.SH 假設的離水高度），航向範圍 ±90°（陀螺角），俯仰範圍 1（≈0°，水平直跑）
//  1 MK14 艉魚雷管 副武器 $a：朝後 ±45°
//  2 甲板砲 5"/25（KS19 代用，同 Essex）副武器 $a；3 40 mm（M1939 "L-60"）副武器 $a；4 目視感測 VIS360.SEE
// 一艘船只有一個主武器（Kuoyi 2026-12-09 規則），其餘副武器。
const fs = require("fs"), path = require("path");
const load = require("../torpedo/fa_umd.cjs"), N = load("nt_core.js"), P = load("pt_core.js");
const out = process.argv[2] || "/tmp/sub", ver = process.argv[3] || "1";
const nt = N.parse(fs.readFileSync(path.join(__dirname, "..", "..", "..", "NT", "OSCAR.NT"), "latin1"));
const set = (k, v) => { N.setF(nt, k, v); if (N.getF(nt, k) !== v) throw new Error(k + " " + N.getF(nt, k)); };
set("year", 1943); set("hp", 400);
set("sigs0", 100); set("sigs1", 100); set("sigs2", 100); set("sigs3", 100);
// 速度：水面 20 節 = 34 呎/秒（OBJ 42/43 = 最高 / 巡航，OSCAR 32）
for (const k of [43, 44]) if (!N.setRaw(nt, "OBJ", k, "34")) throw new Error("spd");
nt.hp = [
  { flags: 0x8, x: 0, up: 8, fwd: 470, slewH: 0, slewP: 0, limH: 16380, limP: 1, type: "MK14.JT", wt: 0, qty: 16, loc: 0 },
  { flags: 0xa, x: 0, up: 8, fwd: -470, slewH: 32760, slewP: 0, limH: 8190, limP: 1, type: "MK14.JT", wt: 0, qty: 8, loc: 0 },
  { flags: 0xa, x: 0, up: 36, fwd: 250, slewH: 0, slewP: 0, limH: 27300, limP: 8190, type: "KS19.JT", wt: 0, qty: 32767, loc: 0 },
  { flags: 0xa, x: 0, up: 72, fwd: 20, slewH: 32760, slewP: 0, limH: 27300, limP: 16380, type: "M1939.JT", wt: 0, qty: 32767, loc: 0 },
  { flags: 0x8, x: 0, up: 0, fwd: 0, slewH: 0, slewP: 0, limH: 0, limP: 0, type: "VIS360.SEE", wt: 0, qty: 1, loc: 0 }
];
P.setStr(nt, "ot_names", 0, "Balao");
P.setStr(nt, "ot_names", 1, "Balao Class SS (USS Archerfish)");
P.setStr(nt, "ot_names", 2, "BALAO.NT");
P.setStr(nt, "shape", 0, "balao.SH");
const txt = N.serialize(nt);
fs.mkdirSync(out, { recursive: true });
for (const nm of ["BALAO_" + ver + ".NT", "BALAO.NT"]) fs.writeFileSync(path.join(out, nm), txt, "latin1");
console.log("BALAO.NT ok", txt.split(/\r?\n/).length, "lines");
