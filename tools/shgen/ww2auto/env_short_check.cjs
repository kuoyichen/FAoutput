// env_short_check.cjs X.PT ...: list envelope blocks whose declared point count is larger than the points written
// (last point speed 0 = FA reads max speed 0 at 0 ft -> plane cannot fly; HO229 2026-12-15).
const fs = require('fs'), vm = require('vm'); const ctx = {}; ctx.globalThis = ctx; vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/../../pt_core.js', 'utf8'), ctx); const P = ctx.PTCore;
for (const f of process.argv.slice(2)) {
  let pt; try { pt = P.parse(fs.readFileSync(f, 'latin1')); } catch (e) { continue; }
  let bad = [];
  P.envList(pt).forEach(e => { if (e.altIdx >= 0 && e.n >= 3) { const L = e.pts[e.n - 1]; if (!L || L[0] === 0) bad.push(e.g + 'G n' + e.n + ' pts' + e.pts.length); } });
  if (bad.length) console.log(f, bad.join(' '));
}
