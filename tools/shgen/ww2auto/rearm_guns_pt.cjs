// node tools/shgen/ww2auto/rearm_guns_pt.cjs : WWII gun JTs into the repo's final WWII PTs (Kuoyi 2026-12-11),
// hardpoint index -> [JT, qty or null = keep]. Only the hardpoint type (and qty where real) changes.
const fs = require('fs'), path = require('path'), vm = require('vm'); const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
const R = path.join(__dirname, '../../..');
vm.runInContext(fs.readFileSync(R + '/tools/pt_core.js', 'utf8'), ctx); const P = ctx.PTCore;
const M = {
  B17: { 1: ['M2_50X2'], 2: ['M2_50X1'], 3: ['M2_50X1'], 4: ['M2_50X2'], 5: ['M2_50X1'], 6: ['M2_50X2'], 7: ['M2_50X1'], 8: ['M2_50X1'], 9: ['M2_50X2'] },
  BF109F4: { 1: ['MG17X2'], 2: ['MG151X1'] },          // F-4: 2 x MG 17 cowl + 1 x MG 151/20 engine gun
  ZERO21: { 1: ['T97X2'], 2: ['T99X2'] },               // A6M2b: 2 x Type 97 7.7 + 2 x Type 99-1 20 mm
  F6F: { 1: ['M2_50X6', 2400] },                        // F6F-5: 6 x .50 (400 rpg)
};
for (const [n, m] of Object.entries(M)) {
  const f = `${R}/PT/${n}.PT`, pt = P.parse(fs.readFileSync(f, 'latin1'));
  for (const [i, [t, q]] of Object.entries(m)) { pt.hp[i].type = t + '.JT'; if (q) pt.hp[i].qty = q; }
  fs.writeFileSync(f, P.serialize(pt), 'latin1'); console.log(n, JSON.stringify(m));
}
