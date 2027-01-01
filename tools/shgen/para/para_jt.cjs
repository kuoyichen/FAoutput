// PARA.JT: paratrooper "weapon" for C47.PT (Kuoyi 2026-12-31). Made from the repo MK82.JT with the PROJ fields
// set so FA.EXE's _PROJProc (0x4C11B0) lets it sink instead of flying a bomb arc:
//  - flags $204E = loadable | gravity drop when unpowered (0x4) | initial 32 fps drop (0x8) | goal speed (0x40)
//    | late collision check; no damage bits, no free-fall arc.  Gravity: +32 ft/s^2 capped at 80 ft/s (0x4C14E4,
//    cap 0x5000 = 80 ft/s in 24.8): FA's slowest possible fall without an EXE patch.
//  - ignition 0 / fuelTime 0 -> phase 2 ("burnt out", 0x4C1170) from launch: gravity on, goal speed = finalSpd,
//    so the soldier slows from the plane's speed to a drift with the decel rate.
//  - removal 400 qs (100 s, 0x4C1215) so even an 8,000 ft jump reaches the ground; small dust puff on landing.
//  - no damage, no crater, weight 250 lb (soldier + kit), shape para.SH, sound &chute.5k (factory).
// usage: node para_jt.cjs OUT.JT
const fs = require('fs'), vm = require('vm'), path = require('path');
const R = path.join(__dirname, '..', '..', '..');
const ctx = { console }; ctx.globalThis = ctx; ctx.window = ctx; vm.createContext(ctx);
for (const f of ['pt_core.js', 'jt_core.js']) vm.runInContext(fs.readFileSync(path.join(R, 'tools', f), 'utf8'), ctx);
const P = ctx.PTCore, J = ctx.JTCore;
const src = fs.readFileSync(path.join(R, 'JT', 'MK82.JT'), 'latin1');
const jt = P.parse(src);
const set = (k, v) => J.setF(jt, k, v);
set('year', 1944); set('weight', 250); set('hp', 0);
for (const k of ['dmgPlane', 'dmgShip', 'dmgStruct', 'dmgArmor', 'dmgOther']) set(k, 0);
set('explType', 18); set('crater', 0);                 // like the gun JTs: smallest puff
J.setRaw(jt, 'OBJ', 42, '0');                          // min speed
J.setRaw(jt, 'OBJ', 43, '22'); J.setRaw(jt, 'OBJ', 44, '22');   // corner / max speed 22 ft/s (15 kt)
J.setRaw(jt, 'OBJ', 45, '^0'); J.setRaw(jt, 'OBJ', 46, '^60');  // accel 0, decel 60 ft/s^2
J.setRaw(jt, 'PROJ', 0, '$204e');
set('podQty', 1); set('guidance', 0); set('ordType', 0);
set('perRound', 1); set('burst', 1); set('carpet', 1); set('delay', 2); set('reload', 4);
set('initSpd', 0); set('finalSpd', 15); set('ignition', 0); set('fuelTime', 0); set('removal', 400);
set('smokeType', 0); set('smokeFreq', 0);
for (const k of ['hit0', 'hit25', 'hit50', 'hit100']) set(k, 0);
set('explLand', 15); set('explWater', 17); set('collRadius', 0); set('collPct', 0);
for (const [lab, n, s] of [['ot_names', 0, 'PARA'], ['ot_names', 1, 'Paratrooper'], ['ot_names', 2, 'PARA.JT'],
                           ['si_names', 0, 'PARA'], ['si_names', 1, 'Paratrooper'], ['si_names', 2, 'PARA.JT'],
                           ['shape', 0, 'para.SH'], ['fireSound', 0, '&chute.5k']]) P.setStr(jt, lab, n, s);
fs.writeFileSync(process.argv[2], P.serialize(jt), 'latin1');
console.log('wrote', process.argv[2]);
