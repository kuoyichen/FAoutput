// load tools/sh_flow.js (UMD) from node scripts in this folder
const fs = require("fs"), path = require("path");
const T = path.join(__dirname, "..", "..");
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(path.join(T, file), "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), Flow = loadUMD("sh_flow.js", () => X86);
module.exports = Flow;
