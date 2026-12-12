// node diff.cjs ORIG.SH HIS.SH -> json: moved vertices (buffer offset, k, inst world pos before/after) + diff byte classes
const fs=require("fs"),path=require("path");const T=path.join(__dirname,"..","..","..");
function loadUMD(f,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,f),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const [fa,fb]=process.argv.slice(2);const A=new Uint8Array(fs.readFileSync(fa)),B=new Uint8Array(fs.readFileSync(fb));
const fl={speed:400,thrust:80,g:256,alt:5000,agl:5000};
const states=[{obj:fl,vars:{_PLgearDown:0,_PLgearPos:0,_PLleftFlap:0,_PLrightFlap:0}},{obj:{speed:0,thrust:0,g:256,alt:17,agl:0},vars:{_PLgearDown:1,_PLgearPos:0,_PLleftFlap:-1,_PLrightFlap:-1},clock:600000}];
const eyes=[];for(const az of [0,60,120,180,240,300])for(const el of [-40,0,40])eyes.push([300*Math.cos(el*Math.PI/180)*Math.sin(az*Math.PI/180),300*Math.sin(el*Math.PI/180),300*Math.cos(el*Math.PI/180)*Math.cos(az*Math.PI/180)]);
const bufs=new Map(),faces=new Map();let CB=0,cro=0;
for(const st of states)for(const eye of eyes){const R=Flow.run(A,{...st,eye});
 for(const b of R.bufs){const I=R.insts[b.inst];if(!bufs.has(b.o))bufs.set(b.o,{n:b.n,T:I.T,inst:b.inst,part:b.inst>0})}
 for(const f of R.faces)faces.set(f.o,{end:f.end,fl:f.fl})}
// file offset of CODE: find via same code bytes; use u8 from R
const R0=Flow.run(A,{...states[0],eye:eyes[0]});const code=R0.code;
// locate code in file
let off=-1;for(let i=0;i<A.length-64;i++){let ok=true;for(let k=0;k<64;k++)if(A[i+k]!==code[k]){ok=false;break}if(ok){off=i;break}}
const h=(u,a)=>(u[a]|u[a+1]<<8)<<16>>16;
function ap(T,v){const m=T.m;return[m[0]*v[0]+m[1]*v[1]+m[2]*v[2]+T.t[0],m[3]*v[0]+m[4]*v[1]+m[5]*v[2]+T.t[1],m[6]*v[0]+m[7]*v[1]+m[8]*v[2]+T.t[2]]}
const moved=[];const cls={};const inBuf=new Set(),inFace=new Set();
for(const [o,b] of bufs){for(let k=0;k<b.n;k++){const q=off+o+6+6*k;for(let j=0;j<6;j++)inBuf.add(q+j);
 const va=[h(A,q),h(A,q+2),h(A,q+4)],vb=[h(B,q),h(B,q+2),h(B,q+4)];
 if(va.some((x,i)=>x!==vb[i]))moved.push({o,k,part:b.part,a:va,b:vb,wa:ap(b.T,va),wb:ap(b.T,vb)})}}
for(const [o,f] of faces)for(let q=off+o;q<off+f.end;q++)inFace.add(q);
for(let i=0;i<A.length;i++)if(A[i]!==B[i]){const c=inBuf.has(i)?"vert":inFace.has(i)?"face":(i<off?"hdr":"other");cls[c]=(cls[c]||[]);cls[c].push(i-off)}
const out={off,classes:Object.fromEntries(Object.entries(cls).map(([k,v])=>[k,v.length])),otherAt:(cls.other||[]).slice(0,40),faceAt:(cls.face||[]).slice(0,40),moved};
fs.writeFileSync(process.argv[4],JSON.stringify(out));
console.log(path.basename(fb),JSON.stringify(out.classes),"moved",moved.length);
