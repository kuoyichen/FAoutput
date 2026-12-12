const fs=require("fs"),path=require("path");const T=path.join(__dirname,"..","..","..");
function loadUMD(f,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,f),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const u8=new Uint8Array(fs.readFileSync(process.argv[2]));
const st={obj:{speed:0,thrust:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLgearPos:0,_PLleftFlap:-1,_PLrightFlap:-1},clock:600000,eye:[-200,50,100]};
const A=Flow.run(u8,st),B=Flow.run(u8,{...st,mem:{6291823:[1024,2]}});
const ka=new Set(A.faces.map(f=>f.o));const nf=B.faces.filter(f=>!ka.has(f.o));
const bufs=[...new Set(nf.map(f=>B.bufs[f.src[0][0]].o))];
const out=bufs.map(o=>{const b=B.bufs.find(x=>x.o===o);const fs_=nf.filter(f=>B.bufs[f.src[0][0]].o===o);const inst=B.insts[b.inst];
 return {o,n:b.n,slot:b.slot,faces:fs_.length,fo:Math.min(...fs_.map(f=>f.o)),end:Math.max(...fs_.map(f=>f.end)),cols:[...new Set(fs_.map(f=>f.col))],pos:inst.pos,rot:inst.rot}});
console.log(JSON.stringify({CB:0,bufs:out}));
