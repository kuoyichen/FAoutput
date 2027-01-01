// sh_flow 的高 LOD 面列表（位移、頂點來源），f8_wing.py 用
const fs = require("fs"), path = require("path"), T = path.join(__dirname, "..", "..") + "/";
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(T + file, "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), F = loadUMD("sh_flow.js", () => X86);
const R = F.run(new Uint8Array(fs.readFileSync(process.argv[2])), {});
process.stdout.write(JSON.stringify(R.faces.map(f => ({ o: f.o, src: f.src }))));
