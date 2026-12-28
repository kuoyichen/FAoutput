// faces drawn by FA for one eye (sh_flow), in draw order
const fs=require('fs');const T='/home/user/FAoutput/tools/';
function loadUMD(file, req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+file,"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"),F=loadUMD("sh_flow.js",()=>X86);
const u8=fs.readFileSync(process.argv[2]);const eyes=JSON.parse(process.argv[3]);const V=JSON.parse(process.argv[4]||'{"_PLgearDown":0}');
const out=eyes.map(eye=>F.run(u8,{vars:V,eye,obj:{stations:[]}}).faces.map(f=>({o:f.o,k:f.key,p:f.pts,fl:f.fl,col:f.col,uv:!!f.uv,n:f.nrm,idx:f.idx,end:f.end})));
console.log(JSON.stringify(out));
