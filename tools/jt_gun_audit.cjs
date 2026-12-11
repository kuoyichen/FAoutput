// node tools/jt_gun_audit.cjs -> gun/cannon JT stats vs real (caliber, rpm, muzzle speed) table for skill/FA_JT_weapons.MD section 3.
// DPS* = dmgPlane x objects per shot x 4 / delay (delay in 1/4 s, assumed; not verified in FA.EXE).
const fs=require("fs"),vm=require("vm");const path=require("path");const T=__dirname+"/";const ctx={};ctx.globalThis=ctx;
for(const f of["pt_core.js","jt_core.js"])vm.runInNewContext(fs.readFileSync(T+f,"utf8"),ctx);
const P=ctx.PTCore,J=ctx.JTCore,D=path.join(__dirname,"..","JT")+"/";
// real: [caliber, rpm (per gun), muzzle m/s, note]
const R={"T30_1.JT":["7.62x51",4000,853,"6-barrel minigun; WWII MG 17 7.92 = 1,200 rpm 755 m/s, M1919 .30 = 1,200 rpm 850 m/s, Type 97 7.7 = 900 rpm 750 m/s"],
"BTR80.JT":["7.62x51",550,853,"same round as T30_1 but dmg 12 vs 30"],
"T12_4.JT":["12.7x99",800,887,"factory = '12.7mm x4 turret': fire rate = 4 guns"],
"20MM_4.JT":["20x110",1100,1010,"factory = '20mm x4'"],
"AAA20.JT":["20x102",1500,1030,"same round as M61, dmg 21 vs 37"],
"M61.JT":["20x102",6000,1050,""],"GSH30.JT":["20x102",6000,1050,"copy of M61.JT"],"SUU16.JT":["20x102",6000,1050,"copy of M61.JT (pod)"],
"GSH23.JT":["23x115",3400,715,"twin-barrel"],"GSH6_23.JT":["23x115",9000,715,"same round as GSh-23, dmg 53 vs 30"],
"NR23.JT":["23x115",850,690,""],"ZSU23.JT":["23x152",4000,970,"x4 barrels"],
"GAU12.JT":["25x137",4200,1100,""],"C_25.JT":["30x113",625,805,"M230 is 30 mm, file says 25"],
"ADEN.JT":["30x111",1300,790,"30 mm with less dmg than 20 mm Mk 12"],"DEFA.JT":["30x113",1300,820,""],
"GSH301.JT":["30x165",1650,860,""],"RBK250.JT":["30x155",900,780,"NR-30 DPS < NR-23"],"AAA30.JT":["30x165",5000,880,""],
"GAU8.JT":["30x173",3900,1070,""],"BK27.JT":["27x145",1700,1025,""],
"C_40.JT":["37x155",400,690,"N-37"],"A_M1939.JT":["37x252",170,880,""],"M1939.JT":["40x311",120,880,""],
"ZSU57.JT":["57x348",240,1000,""],"KS12.JT":["85 mm",15,792,""],"KS19.JT":["100 mm",15,1000,""],"PHALANX.JT":["20x102",4500,1100,""]};
const rows=["| JT | Weapon | Caliber | Real rpm | Real m/s → kt | JT speed | Ammo/shot | Objects/shot | Delay ¼s | Dmg/hit (air) | DPS* | Note |","|---|---|---|---|---|---|---|---|---|---|---|---|"];
for(const n of Object.keys(R)){const jt=P.parse(fs.readFileSync(D+n,"latin1")),g=k=>J.getF(jt,k);const [c,rpm,ms,note]=R[n];
const dps=Math.round(g("dmgPlane")*g("burst")*4/Math.max(1,g("delay")));
rows.push(`| ${n} | ${P.str(jt,"ot_names",1)} | ${c} | ${rpm} | ${ms} → ${Math.round(ms*1.944)} | ${g("finalSpd")} | ${g("perRound")} | ${g("burst")} | ${g("delay")} | ${g("dmgPlane")} | ${dps} | ${note} |`);}
console.log(rows.join("\n"));
