const fs=require("fs");const T=require("path").join(__dirname,"..","..","..","tools")+"/";
function loadUMD(file,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+file,"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"),F=loadUMD("sh_flow.js",()=>X86);
const [,,sh,clock,ex,eu,ef,out]=process.argv;
const R=F.run(new Uint8Array(fs.readFileSync(sh)),{clock:+clock,eye:[+ex,+eu,+ef],obj:false});
const faces=R.faces.map(f=>({p:f.pts,c:f.col&255,fl:f.fl,uv:f.uv,n:f.nrm,inst:f.inst}));
fs.writeFileSync(out,JSON.stringify({faces,x86:R.x86.filter(r=>!r.ok).length,unk:R.unknown.length}));
console.log(faces.length,'faces; x86 fails',R.x86.filter(r=>!r.ok).length);
