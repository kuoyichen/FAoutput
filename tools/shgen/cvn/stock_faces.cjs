const fs=require("fs");const T=require("path").join(__dirname,"..","..","..","tools")+"/";
function loadUMD(file,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(T+file,"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const V=Flow.run(new Uint8Array(fs.readFileSync(process.argv[2])),{obj:false});
fs.writeFileSync(process.argv[3],JSON.stringify(V.faces.map(f=>({pts:f.pts,uv:f.uv||null,col:f.col,fl:f.fl,n:f.n||null}))));
