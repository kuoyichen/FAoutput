// thin untextured store faces: drawn with stations loaded, not with empty stations; 4+ corners; a corner < T from its neighbours' line
const fs = require('fs'); const TD = require('path').join(__dirname, '../../');
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(TD + file, "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
globalThis.__W = new Set();
const X86 = loadUMD("sh_x86.js");
const FSRC = fs.readFileSync(TD + "sh_flow.js", "utf8").replace("w8: (a, v) => { if (a < img.length) img[a] = v;", "w8: (a, v) => { if (a >= CB && a < cEnd) globalThis.__W.add(a - CB); if (a < img.length) img[a] = v;");
if (!FSRC.includes("__W")) throw new Error("patch");
const F = (() => { const m = { exports: {} }; new Function("module", "exports", "require", "self", FSRC)(m, m.exports, () => X86, undefined); return m.exports; })();
const T = +(process.env.T || 0.6);
const NAMES = ["AIM-9M","AIM-120C","AIM-7M","AIM-54C","MK-82","MK-83","MK-84","GBU-10","GBU-12","GBU-16","GBU-24","GBU-31","GBU-38","AGM-88","AGM-65","AGM-84","AGM-154",
 "LAU-10","LAU-61","CBU-87","CBU-97","MK-20","TANK","R-73","R-27R","R-77","AA-11","AA-10","FAB-500","KAB-500","Kh-31P","Kh-58","Kh-29","S-8K","S-5M","B-8M","AGM-45","AGM-62","AGM-12","AIM-4","ALQ-131","SUU-25","B61"];
function metric(P) {
  const n = P.length; let m = 1e9;
  for (let i = 0; i < n; i++) {
    const a = P[(i - 1 + n) % n], b = P[i], c = P[(i + 1) % n];
    const ac = [c[0]-a[0], c[1]-a[1], c[2]-a[2]], ab = [b[0]-a[0], b[1]-a[1], b[2]-a[2]];
    const cr = [ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]];
    const L = Math.hypot(...ac); m = Math.min(m, L ? Math.hypot(...cr) / L : 0);
  }
  return m;
}
const out = {};
for (const path of process.argv.slice(2)) {
  const u8 = new Uint8Array(fs.readFileSync(path)); const nm = path.split('/').pop(); globalThis.__W = new Set();
  const E = F.run(u8, { obj: { stations: [] } }); const empty = new Set(E.faces.map(f => f.o));
  const st = new Map();
  for (const w of NAMES) {
    const R = F.run(u8, { obj: { stations: Array.from({ length: 16 }, () => [w, 4]) } });
    for (const f of R.faces) if (!empty.has(f.o) && !st.has(f.o)) st.set(f.o, Object.assign(f, { by: w }));
  }
  const V = F.run(u8, { obj: false }); for (const f of V.faces) if (!empty.has(f.o) && !st.has(f.o)) st.set(f.o, Object.assign(f, { by: 'default' }));
  const thin = [];
  for (const f of st.values()) {
    if (f.idx.length < 4 || (f.fl & 4) || f.pts.some(p => !p)) continue;
    const m = metric(f.pts); let wr = false; for (let a = f.o; a < f.end; a++) if (globalThis.__W.has(a)) wr = true; if (m < T) thin.push({ wr, o: f.o, end: f.end, n: f.idx.length, m: +m.toFixed(3), col: f.col, fl: f.fl, by: f.by, pts: f.pts });
  }
  thin.sort((a, b) => a.o - b.o);
  out[nm] = { size: u8.length, store: st.size, thin, err: E.error || null, unk: E.unknown.length };
  console.log(`${nm}: ${u8.length} B, store faces ${st.size}, thin ${thin.length}${E.error ? ' ERR ' + E.error : ''}${E.unknown.length ? ' unk ' + E.unknown.length : ''}`);
}
fs.writeFileSync(process.env.OUT || 'thinscan.json', JSON.stringify(out));
