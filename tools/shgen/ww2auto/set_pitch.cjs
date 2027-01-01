// node setpitch.cjs IN.PT OUT.PT DEG : PLANE[65] parked pitch (Kuoyi 2026-12-12: wheels changed -> both wheels on the ground)
const fs = require('fs'), vm = require('vm'); const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/../../pt_core.js', 'utf8'), ctx); const P = ctx.PTCore;
const [a, b, d] = process.argv.slice(2);
const pt = P.parse(fs.readFileSync(a, 'latin1')); const old = P.get ? P.get(pt, 'PLANE', 65) : '?';
P.set(pt, 'PLANE', 65, +d); fs.writeFileSync(b, P.serialize(pt), 'latin1'); console.log(a.split('/').pop(), 'PLANE[65]', old, '->', d);
