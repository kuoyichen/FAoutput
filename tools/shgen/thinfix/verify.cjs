// before/after draw-list check for thinfix: every state draws the same faces, except the fixed thin faces,
// which must be replaced by pieces covering the same corners with the same total area, colour and flags.
const fs = require('fs'); const TD = require('path').join(__dirname, '../../');
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(TD + file, "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), F = loadUMD("sh_flow.js", () => X86);
const [A, B, J] = process.argv.slice(2); const DROP = process.argv.includes('--drop');
const ua = new Uint8Array(fs.readFileSync(A)), ub = new Uint8Array(fs.readFileSync(B));
const scan = JSON.parse(fs.readFileSync(J)); const thin = new Set(Object.values(scan)[0].thin.map(t => t.o));
const NAMES = ["AIM-9M","AIM-120C","AIM-7M","AIM-54C","MK-82","MK-83","MK-84","GBU-10","GBU-12","GBU-16","GBU-24","GBU-31","AGM-88","AGM-65","AGM-84","LAU-10","CBU-87","CBU-97","TANK","R-73","R-27R","R-77","Kh-31P","B-8M","FAB-500","AIM-4","AGM-45"];
const imp = F.run(ua, { obj: false }).imp || {};
const vnames = Object.keys(imp).filter(k => /^_PL/.test(k));
let seed = 1; const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
const states = [];
for (const eye of [[4000, 2500, 6000], [-3000, -2000, -5000], [6000, 300, -1000]]) {
  states.push({ obj: false, eye }); states.push({ obj: { stations: [] }, eye });
  for (const n of NAMES) states.push({ obj: { stations: Array.from({ length: 16 }, () => [n, 4]) }, eye });
}
for (let i = 0; i < 60; i++) {   // random control states: stick, flaps, gear, sweep... with mixed stores, player or not
  const vars = {}; for (const v of vnames) vars[v] = [0, 1, -1, 255, 0xff, Math.floor(rnd() * 64) - 32, Math.floor(rnd() * 4000)][Math.floor(rnd() * 7)];
  const mem = { 0x5451E8: [Math.floor(rnd() * 32000) - 16000, 4], 0x5451EC: [Math.floor(rnd() * 32000) - 16000, 4] };
  const st = Array.from({ length: 16 }, () => rnd() < 0.3 ? null : [NAMES[Math.floor(rnd() * NAMES.length)], 1 + Math.floor(rnd() * 3)]);
  states.push({ vars, mem, clock: 1000 + Math.floor(rnd() * 100000), eye: [rnd() * 8000 - 4000, rnd() * 8000 - 4000, rnd() * 8000 - 4000],
    obj: { stations: st, player: rnd() < 0.5, speed: Math.floor(rnd() * 600), thrust: Math.floor(rnd() * 100), bank: Math.floor(rnd() * 65536) - 32768, g: 256 + Math.floor(rnd() * 1500) } });
}
const key = p => p.map(v => v.map(x => Math.round(x * 100) / 100).join(',')).join(' ');
const newell = P => { let n = [0, 0, 0]; for (let i = 0; i < P.length; i++) { const a = P[i], b = P[(i + 1) % P.length]; n[0] += a[1] * b[2] - a[2] * b[1]; n[1] += a[2] * b[0] - a[0] * b[2]; n[2] += a[0] * b[1] - a[1] * b[0]; } return n; };
let bad = 0, nThin = 0, nRuns = 0, errs = 0;
for (const s of states) {
  const ra = F.run(ua, s), rb = F.run(ub, s); nRuns++;
  if ((ra.error || '') !== (rb.error || '') || ra.unknown.length !== rb.unknown.length || ra.x86.filter(x => !x.ok).length !== rb.x86.filter(x => !x.ok).length) { errs++; if (errs < 4) console.log('run state differs', ra.error, rb.error, ra.unknown.length, rb.unknown.length); }
  const fa = ra.faces, fb = rb.faces; let j = 0, ok = true;
  for (let i = 0; i < fa.length && ok; i++) {
    const f = fa[i];
    if (!thin.has(f.o)) {
      const g = fb[j++];
      if (!g || g.col !== f.col || g.fl !== f.fl || key(g.pts) !== key(f.pts) || (f.uv && JSON.stringify(f.uv) !== JSON.stringify(g.uv))) { ok = false; console.log('mismatch at', i, f.o.toString(16), g && g.o.toString(16)); }
      continue;
    }
    nThin++;
    // pieces = the consecutive faces from the block whose corners are all corners of f; their Newell vectors must add up
    const want = newell(f.pts), corners = new Set(f.pts.map(p => key([p]))); const got = [0, 0, 0]; let k = 0;
    const dist = () => Math.hypot(got[0] - want[0], got[1] - want[1], got[2] - want[2]);
    if (DROP) {   // sliver drop: exactly one face, same colour/flags, fewer corners, all from the original
      const g = fb[j];
      if (!g || g.col !== f.col || g.fl !== f.fl || g.pts.length >= f.pts.length || !g.pts.every(p => corners.has(key([p])))) { ok = false; console.log('drop face', f.o.toString(16)); }
      j++; continue;
    }
    const zero = Math.hypot(...want) < 1e-6;
    while (j < fb.length && (dist() > 1e-6 || (zero && !k))) {
      const g = fb[j];
      if (g.col !== f.col || g.fl !== f.fl || !g.pts.every(p => corners.has(key([p])))) break;
      const n = newell(g.pts); got[0] += n[0]; got[1] += n[1]; got[2] += n[2]; j++; k++;
    }
    if (dist() > 1e-6 || !k) { ok = false; console.log('thin face', f.o.toString(16), 'newell', want, 'pieces', got, k); }
  }
  if (ok && j !== fb.length) { ok = false; console.log('extra faces after', fb.length - j); }
  if (!ok) { bad++; if (bad > 3) break; }
}
console.log(`${A.split('/').pop()} -> ${B.split('/').pop()}: ${nRuns} states, ${bad} differ, thin faces drawn ${nThin}, run-status differ ${errs}`);
process.exit(bad || errs ? 1 : 0);
