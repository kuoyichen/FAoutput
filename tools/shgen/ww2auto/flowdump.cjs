// node flowdump.cjs X.SH out.json state az el [dist]   (state: flight | parked | player | flaps | ab)
// Runs the SH like FA.EXE (tools/sh_flow.js) for one eye and writes the drawn faces in draw order (x, fwd, up + uv).
const fs = require("fs"), path = require("path");
const T = path.join(__dirname, "..", "..");
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(path.join(T, file), "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), Flow = loadUMD("sh_flow.js", () => X86);
const [fn, out, state, azs, els, ds] = process.argv.slice(2);
const u8 = new Uint8Array(fs.readFileSync(fn));
const fl = { speed: 400, thrust: 80, g: 256, alt: 5000, agl: 5000 };
const ST = {
  flight: { obj: fl, vars: { _PLgearDown: 0, _PLgearPos: 0, _PLleftFlap: 0, _PLrightFlap: 0 } },
  player: { obj: { ...fl, player: true }, vars: { _PLgearDown: 0, _PLgearPos: 0, _PLleftFlap: 0, _PLrightFlap: 0 } },
  ab: { obj: { ...fl, thrust: 100 }, vars: { _PLgearDown: 0, _PLgearPos: 0, _PLleftFlap: 0, _PLrightFlap: 0, _PLafterBurner: 1 } },   // afterburner lit (flame previews)
  flaps: { obj: { ...fl, player: true }, vars: { _PLgearDown: 0, _PLgearPos: 0, _PLleftFlap: -1, _PLrightFlap: -1 } },   // ww2auto FLAP preview
  parked: { obj: { speed: 0, thrust: 0, g: 256, alt: 17, agl: 0 }, vars: { _PLgearDown: 1, _PLgearPos: 0, _PLleftFlap: -1, _PLrightFlap: -1 }, clock: 600000 },
  parkednf: { obj: { speed: 0, thrust: 0, g: 256, alt: 17, agl: 0 }, vars: { _PLgearDown: 1, _PLgearPos: 0, _PLleftFlap: 0, _PLrightFlap: 0 }, clock: 600000 },   // parked with flaps up (gear checks vs no-flap masters)
};
const st = ST[state || "parked"], a = (+azs) * Math.PI / 180, e = (+els) * Math.PI / 180, dist = +ds || 3000;
const ex = dist * Math.cos(e) * Math.sin(a), ef = dist * Math.cos(e) * Math.cos(a), eu = dist * Math.sin(e);
// FD_STATIONS='[null,null,["Mk-13",1]]' loads stations (index = PT hardpoint)
if (process.env.FD_STATIONS) st.obj = { ...st.obj, stations: JSON.parse(process.env.FD_STATIONS) };
// FD_MEM='{"6291823":[1024,2]}' writes FA memory (e.g. obj 0x600000+0x16F hook bit 0x400)
// FD_OBJ='{"speed":0,"thrust":0}' overrides the object state (e.g. stopped props in the air for wrecks)
if (process.env.FD_OBJ) st.obj = { ...st.obj, ...JSON.parse(process.env.FD_OBJ) };
if (process.env.FD_MEM) st.mem = { ...(st.mem || {}), ...JSON.parse(process.env.FD_MEM) };
const R = Flow.run(u8, { ...st, eye: [ex, eu, ef] });
fs.writeFileSync(out, JSON.stringify({ error: R.error || null, eye: [ex, ef, eu], faces: R.faces.map(f => ({ col: f.col, fl: f.fl, uv: f.uv, P: f.pts, n: f.nrm })) }));
