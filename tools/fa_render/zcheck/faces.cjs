const fs=require('fs');const T=require('path').join(__dirname,'..','..','/');
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(T + file, "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), F = loadUMD("sh_flow.js", () => X86);
const u8=fs.readFileSync(process.argv[2]);
const st=JSON.parse(process.argv[3]);const eye=JSON.parse(process.argv[4]);const V={_PLgearDown:0};if(process.argv[5])V._PLswingWing=+process.argv[5];
const R=F.run(u8,{vars:V,eye,obj:{stations:st},mem:{[0x610081]:[0x6100C0,4],[0x610080]:[8,1]}});
const E=F.run(u8,{vars:V,eye,obj:{stations:[]}});const emp=new Set(E.faces.map(f=>f.o+'#'+f.key));
console.log(JSON.stringify(R.faces.map(f=>({o:f.o,k:f.key,p:f.pts,s:emp.has(f.o+'#'+f.key)?0:1,fl:f.fl}))));
