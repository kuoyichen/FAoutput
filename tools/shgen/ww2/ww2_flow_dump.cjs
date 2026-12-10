// node ww2_flow_dump.cjs X.SH out.json [dist]
// Runs the SH like FA.EXE (tools/sh_flow.js) in a few states x eye positions and writes the drawn faces (draw order,
// SH space x/fwd/up) for ww2_check.py: concave / degenerate faces, stale vertex slots, painter vs z-buffer, holes.
const fs = require("fs"), path = require("path");
const T = path.join(__dirname, "..", "..");
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(path.join(T, file), "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), Flow = loadUMD("sh_flow.js", () => X86);
const [fn, out, distArg] = process.argv.slice(2);
const u8 = new Uint8Array(fs.readFileSync(fn));
const fl = { speed: 400, thrust: 80, g: 256, alt: 5000, agl: 5000 };
const STATES = {
  flight: { obj: fl, vars: { _PLgearDown: 0, _PLgearPos: 0, _PLleftFlap: 0, _PLrightFlap: 0 } },
  player: { obj: { ...fl, player: true }, vars: { _PLgearDown: 0, _PLgearPos: 0, _PLleftFlap: 0, _PLrightFlap: 0 } },
  parked: { obj: { speed: 0, thrust: 0, g: 256, alt: 17, agl: 0 }, vars: { _PLgearDown: 1, _PLgearPos: 0, _PLleftFlap: -1, _PLrightFlap: -1 }, clock: 600000 },
};
// size from a first run
const r0 = Flow.run(u8, { ...STATES.flight, eye: [4000, 2500, 6000] });
let rad = 10; for (const f of r0.faces) for (const p of f.pts) if (p) rad = Math.max(rad, Math.hypot(p[0], p[1], p[2]));
const dist = +distArg || Math.max(400, rad * 4);
const views = []; for (const el of [-60, -25, 0, 25, 60]) for (let az = 0; az < 360; az += 45) views.push([az, el]);
const res = { file: path.basename(fn), radius: rad, dist, runs: [] };
for (const [name, st] of Object.entries(STATES)) for (const [az, el] of views) {
  const a = az * Math.PI / 180, e = el * Math.PI / 180;
  const ex = dist * Math.cos(e) * Math.sin(a), ef = dist * Math.cos(e) * Math.cos(a), eu = dist * Math.sin(e);   // eye x, fwd, up
  let R; try { R = Flow.run(u8, { ...st, eye: [ex, eu, ef] }); } catch (err) { res.runs.push({ state: name, az, el, error: String(err) }); continue; }
  res.runs.push({ state: name, az, el, eye: [ex, ef, eu], error: R.error || null, unknown: (R.unknown || []).length,
    x86bad: (R.x86 || []).filter(x => !x.ok).length,
    faces: R.faces.map(f => ({ o: f.o, fl: f.fl, col: f.col, nrm: f.nrm, pts: f.pts })) });
}
fs.writeFileSync(out, JSON.stringify(res));
console.log("runs", res.runs.length, "radius", rad.toFixed(0), "dist", dist.toFixed(0));
