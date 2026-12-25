const fs=require('fs');const T=require('path').join(__dirname,'..','..','..')+'/';
function loadUMD(file, req) { const m = { exports: {} }; new Function("module", "exports", "require", "self", fs.readFileSync(T + file, "utf8"))(m, m.exports, req || (x => { throw new Error(x); }), undefined); return m.exports; }
const X86 = loadUMD("sh_x86.js"), F = loadUMD("sh_flow.js", () => X86);
const u8=fs.readFileSync(process.argv[2]);const eyes=JSON.parse(process.argv[3]);
const out=eyes.map(eye=>{const R=F.run(u8,{vars:{_PLgearDown:+(process.env.GEAR||0)},eye,obj:{stations:[]}});
 return R.faces.map(f=>({o:f.o,p:f.pts,n:f.nrm,fl:f.fl,inst:f.inst}));});
console.log(JSON.stringify(out));
