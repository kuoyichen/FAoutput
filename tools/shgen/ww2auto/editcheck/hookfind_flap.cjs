// node hookfind_flap.cjs X.SH BOX.json : face records after which flap plates draw in correct painter order (96 eyes):
//   above = drawn before every upper-wing face in the flap boxes when the eye is above; below = drawn after every
//   lower-wing face when the eye is below.  Only body-frame faces (not inside a C4 part).
// BOX = [[xmin,xmax,fmin,fmax,umin,umax], ...] (x, fwd, up units).  Prints JSON {above, below, sa, sb, na, nb}.
const fs=require("fs"),path=require("path");const T=path.join(__dirname,"..","..","..");
function loadUMD(file,req){const m={exports:{}};new Function("module","exports","require","self",fs.readFileSync(path.join(T,file),"utf8"))(m,m.exports,req||(x=>{throw new Error(x)}),undefined);return m.exports;}
const X86=loadUMD("sh_x86.js"),Flow=loadUMD("sh_flow.js",()=>X86);
const u8=new Uint8Array(fs.readFileSync(process.argv[2]));const B=JSON.parse(fs.readFileSync(process.argv[3]));
const inb=p=>B.some(b=>p[0]>=b[0]&&p[0]<=b[1]&&p[1]>=b[2]&&p[1]<=b[3]&&p[2]>=b[4]&&p[2]<=b[5]);
const fl={speed:400,thrust:80,g:256,alt:5000,agl:5000};const SA={},SB={},RK={};let na=0,nb=0;
for(let az=0;az<360;az+=30)for(const el of[-70,-45,-20,-8,8,20,45,70]){const a=az*Math.PI/180,e=el*Math.PI/180,d=4000;
 const R=Flow.run(u8,{obj:{...fl,player:true},vars:{_PLgearDown:0,_PLgearPos:0,_PLleftFlap:0,_PLrightFlap:0},eye:[d*Math.cos(e)*Math.sin(a),d*Math.sin(e),d*Math.cos(e)*Math.cos(a)]});
 let lo=-1,hi=1e9;R.faces.forEach((f,i)=>{const P=f.pts.filter(p=>p);if(P.length<3||!f.nrm||!P.every(inb))return;
  if(f.nrm[1]<0)lo=Math.max(lo,i);if(f.nrm[1]>0)hi=Math.min(hi,i)});
 const S=el>0?SA:SB;if(el>0)na++;else nb++;
 const seen=new Set();R.faces.forEach((f,i)=>{if(seen.has(f.o)||f.inst!==0)return;seen.add(f.o);if(el>0?i<hi:i>lo)S[f.o]=(S[f.o]||0)+1;if(el<0)RK[f.o]=Math.min(RK[f.o]??1e9,i/R.faces.length)})}
// tie-break: above -> the latest such face (closest to the wing), below -> the earliest
const pick=(S,late)=>Object.entries(S).sort((a,b)=>b[1]-a[1]||(late?(+b[0])-(+a[0]):(+a[0])-(+b[0])))[0]||[null,0];
const A=pick(SA,true);let Bb=pick(SB,false);
if(process.env.HF_LAST){const k=Object.entries(RK).sort((a,b)=>b[1]-a[1])[0];Bb=[k[0],'last '+k[1].toFixed(3)]}
console.log(JSON.stringify({above:A[0]?+A[0]:null,sa:A[1],na,below:Bb[0]?+Bb[0]:null,sb:Bb[1],nb}));
