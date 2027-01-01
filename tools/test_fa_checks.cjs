// node tools/test_fa_checks.cjs : tools/fa_checks.js (web editors' rule checks) must agree with the Python checkers on every repo file.
//   PT/ : envelope div0 = tools/pt_envfix.py check (0 risky), gun rule = tools/pt_gun_check.py (also with every hardpoint forced Secondary)
//   NT/ : no FAIL, like tools/nt_check.py
// plus 3000 random envelope blocks: envRisky / envFix vs pt_envfix.risky / fix_lines.
const fs = require("fs"), path = require("path"), vm = require("vm"), cp = require("child_process"), os = require("os");
const ROOT = path.join(__dirname, "..");
const load = f => { const ctx = { module: { exports: {} }, globalThis: {}, console }; ctx.window = undefined; ctx.require = n => mods[path.basename(n)];
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, "tools", f), "utf8"), ctx); return ctx.module.exports; };
const mods = {}; mods["pt_core.js"] = load("pt_core.js"); mods["nt_core.js"] = load("nt_core.js"); const C = load("fa_checks.js"), P = mods["pt_core.js"], N = mods["nt_core.js"];
const guns = C.gunsFromTable(fs.readFileSync(path.join(ROOT, "skill/FA_JT_weapons.MD"), "utf8"));
const pf = t => { try { return P.get(P.parse(fs.readFileSync(path.join(ROOT, "JT", t), "latin1")), "PROJ", 0) >>> 0; } catch (e) { return null; } };
let bad = 0; const py = (...a) => cp.spawnSync("python3", a, { cwd: ROOT, encoding: "utf8" }).stdout;
// PT
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "fachk")); let env = 0, gun = 0, gunAll = 0;
for (const f of fs.readdirSync(path.join(ROOT, "PT")).filter(f => /\.PT$/i.test(f))) {
  const t = fs.readFileSync(path.join(ROOT, "PT", f), "latin1"), r = C.ptChecks(P.parse(t), { name: f, P, guns });
  env += r.filter(x => /^Envelope G/.test(x.en)).length; gun += r.filter(x => /fixed gun/.test(x.en)).length;
  const L = t.split("\n"); for (let i = 0; i < L.length; i++) if (/^;-------- hardpoint \d+/.test(L[i].trim()))
    L[i + 1] = L[i + 1].replace(/word (\$?[0-9a-fA-F]+)/, (m, v) => "word $" + (((v[0] === "$" ? parseInt(v.slice(1), 16) : +v) | 2) & 0xffff).toString(16));
  const u = L.join("\n"); fs.writeFileSync(path.join(tmp, f), u, "latin1");
  gunAll += C.ptChecks(P.parse(u), { name: f, P, guns }).filter(x => /fixed gun/.test(x.en)).length;
}
const pyEnv = +(/(\d+) PT file/.exec(py("tools/pt_envfix.py", "check", "PT")) || [])[1], pyGun = +(/^(\d+) fixed/m.exec(py("tools/pt_gun_check.py", "PT")) || [])[1], pyGunAll = +(/^(\d+) fixed/m.exec(py("tools/pt_gun_check.py", tmp)) || [])[1];
console.log(`PT envelope: js ${env} / py ${pyEnv}; guns: js ${gun} / py ${pyGun}; all-Secondary guns: js ${gunAll} / py ${pyGunAll}`);
if (env !== pyEnv || gun !== pyGun || gunAll !== pyGunAll) bad++;
// NT
let ntFail = 0; for (const f of fs.readdirSync(path.join(ROOT, "NT")).filter(f => /\.NT$/i.test(f))) { const nt = N.parse(fs.readFileSync(path.join(ROOT, "NT", f), "latin1"));
  const r = C.ntChecks(nt, { name: f.toUpperCase(), P, cls: N.getF(nt, "cls"), projFlags: pf }).filter(x => x.sev === "fail"); if (r.length) { ntFail++; console.log("NT FAIL", f, r[0].en); } }
const pyNt = +(/(\d+) FAIL/.exec(py("tools/nt_check.py", "NT")) || [])[1]; console.log(`NT FAIL: js ${ntFail} / py ${pyNt}`); if (ntFail !== pyNt) bad++;
// envelope fuzz
let s = 7; const R = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648, cases = [];
for (let t = 0; t < 3000; t++) { const n = 2 + Math.floor(R() * 8), pts = []; for (let k = 0; k < 20; k++) pts.push([100, k < n ? [0, 0, 1000, 1000, 5000, 20000][Math.floor(R() * 6)] : 0]);
  const e = { g: 1, n, altIdx: 0, spdIdx: 0, pts }; cases.push({ n, pts, risky: C.envRisky(e), fixed: C.envFix(e).pts.map(p => p[1]) }); }
fs.writeFileSync(path.join(tmp, "fz.json"), JSON.stringify(cases));
const out = py("-c", `
import json,sys,importlib.util
spec=importlib.util.spec_from_file_location('ef','tools/pt_envfix.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
bad=0
for c in json.load(open(sys.argv[1])):
    pts=[tuple(p) for p in c['pts']]
    if m.risky(c['n'],pts)!=c['risky']: bad+=1
    L=[';--- envelope for G = 1','\\tword 1','\\tword %d'%c['n'],'\\tword 0','\\tword 0']
    for sp,al in pts: L+=['\\tword %d'%sp,'\\tdword %d'%al]
    m.fix_lines(L); _,p2=m.decode(L,list(range(1,len(L))))
    if [a for _,a in p2]!=c['fixed']: bad+=1
print(bad)`, path.join(tmp, "fz.json"));
console.log("envelope fuzz mismatches:", out.trim()); if (out.trim() !== "0") bad++;
fs.rmSync(tmp, { recursive: true, force: true });
console.log(bad ? "FAIL" : "OK"); process.exit(bad ? 1 : 0);
