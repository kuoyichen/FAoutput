// vmove.cjs IN.SH OUT.SH "x,f,u=>x,f,u" ... : move every body/part vertex at world point A to B (identity-transform buffers only)
const fs=require("fs"),path=require("path");const T=path.join(__dirname,"..","..","..");
function loadUMD(f,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,f),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const [fi,fo,...mv]=process.argv.slice(2);const A=new Uint8Array(fs.readFileSync(fi));
const M=mv.map(s=>s.split("=>").map(t=>t.split(",").map(Number)));
const states=[{obj:{speed:400,thrust:80,g:256,alt:5000,agl:5000},vars:{_PLgearDown:0,_PLleftFlap:0,_PLrightFlap:0}},{obj:{speed:0,thrust:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLleftFlap:-1,_PLrightFlap:-1},clock:600000}];
const bufs=new Map();let code;
for(const st of states)for(const az of [0,60,120,180,240,300])for(const el of [-40,0,40]){const e=[300*Math.cos(el*Math.PI/180)*Math.sin(az*Math.PI/180),300*Math.sin(el*Math.PI/180),300*Math.cos(el*Math.PI/180)*Math.cos(az*Math.PI/180)];
 const R=Flow.run(A,{...st,eye:e});code=code||R.code;for(const b of R.bufs)if(!bufs.has(b.o))bufs.set(b.o,{n:b.n,T:R.insts[b.inst].T})}
let off=-1;for(let i=0;i<A.length-64;i++){let ok=true;for(let k=0;k<64;k++)if(A[i+k]!==code[k]){ok=false;break}if(ok){off=i;break}}
const h=(a)=>(A[a]|A[a+1]<<8)<<16>>16;const B=Buffer.from(A);let n=0;
for(const [o,b] of bufs){const m=b.T.m,t=b.T.t;const id=m.join()==="1,0,0,0,1,0,0,0,1"&&t.every(x=>x===0);
 for(let k=0;k<b.n;k++){const q=off+o+6+6*k;const v=[h(q),h(q+2),h(q+4)];
  for(const [a,c] of M)if(v.every((x,i)=>x===a[i])){if(!id){console.log("skip non-identity buf",o);continue}
   for(let j=0;j<3;j++)B.writeInt16LE(c[j],q+2*j);n++;console.log("buf",o,"k",k,v.join(),"->",c.join())}}}
fs.writeFileSync(fo,B);console.log("moved",n);
