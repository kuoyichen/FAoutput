// ZERO32 / ZERO52 PTs from ZERO21.PT (Kuoyi 2026-12-16: "both PTs compared with the real aircraft, edit the Type 21").
// Usage: node zero_var_pt.cjs ZERO21.PT 32|52 OUT.PT
// Same FA flight-model method as zero21_fm.cjs (high-G blocks end below Vmax), with each type's own 1G envelope.
// Sources: A6M3 Model 32 - Sakae 21 1,130 hp, 544 km/h (294 kt) at 6,000 m, 6,000 m in 7 min 19 s, ceiling 11,050 m,
//   empty 1,807 kg, loaded 2,535 kg, 470 l internal, clipped 11.0 m wing (better roll at speed), 2 x 7.7 mm Type 97
//   + 2 x 20 mm Type 99-1 with 100-round drums.  A6M5 Model 52 - Sakae 21 1,130 hp, 565 km/h (305 kt) at 6,000 m,
//   6,000 m in 7 min 1 s, ceiling 11,740 m, empty 1,876 kg, loaded 2,733 kg, 570 l internal, dive limit 740 km/h,
//   2 x 7.7 mm Type 97 + 2 x 20 mm Type 99-2 (100 rpg), 2 x 60 kg or a 250 kg bomb (Francillon "Japanese Aircraft of
//   the Pacific War"; Mikesh "Zero"; Wikipedia "Mitsubishi A6M Zero" variants/specifications).
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const [inp,ver,out]=process.argv.slice(2);
const V={
 '32':{names:['ZERO32','Zero Fighter Type 32 A6M3'],year:1942,
   LOW:[[0,122],[10000,138],[20000,162],[27000,195],[32000,235],[35000,290],[36250,340]],
   HIGH:[[0,425],[6000,450],[12000,474],[19685,496],[25000,482],[30000,452],[33500,405],[35500,362],[36250,340]],
   TOP:36250,thr:3100,empty:4400,fuel:750,max:6900,roll:100,gun2:['T99X2.JT',200]},
 '52':{names:['ZERO52','Zero Fighter Type 52 A6M5'],year:1943,
   LOW:[[0,125],[10000,142],[20000,168],[28000,200],[33000,240],[36500,300],[38520,350]],
   HIGH:[[0,440],[6000,465],[12000,490],[19685,515],[25000,500],[30000,470],[34000,425],[37000,380],[38520,350]],
   TOP:38520,thr:3150,empty:4550,fuel:900,max:7200,roll:90,gun2:['T992X2.JT',200]}}[ver];
if(!V) throw 'version 32 or 52';
const pt=P.parse(fs.readFileSync(inp,'latin1'));
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const HF={1:1,2:1,3:0.98,4:0.94,5:0.88,6:0.82,7:0.78,'-1':0.95,'-2':0.85,'-3':0.75};
const LA=V.LOW.map(p=>p[0]).slice(0,-1), HA=V.HIGH.map(p=>p[0]).slice(0,-1).reverse();
function env(n){
  const k=n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.75);
  const lo=h=>lerp(V.LOW,h)*k, hi=h=>lerp(V.HIGH,h)*(HF[n]??1);
  let top=0; for(let h=0;h<=V.TOP;h+=50) if(lo(h)<=hi(h)) top=h;
  if(lo(0)>hi(0)) return null;
  const alts=LA.filter(a=>a<top-1500);
  const pts=alts.map(a=>[Math.round(lo(a)),a]); pts.push([Math.round((lo(top)+hi(top))/2),top]);
  HA.filter(a=>a<top-1500).forEach(a=>pts.push([Math.round(hi(a)),a]));
  if(pts.length>20) throw 'envelope > 20 points';
  let si=0; pts.forEach((p,i)=>{ if(i>alts.length && p[0]>=pts[si][0]) si=i; }); if(si<=alts.length) si=pts.length-1;
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:si,pts};
}
if(P.get(pt,'PLANE',2)!==-4||P.get(pt,'PLANE',3)!==8) throw 'gMin/gMax must stay -4/8';
P.envList(pt).forEach((e,gi)=>{
  let v=(e.g>=-3&&e.g<=7)?env(e.g):null;
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v);
});
P.setF(pt,'thrMil',V.thr); P.setF(pt,'thrAB',0); P.setF(pt,'emptyWt',V.empty); P.setF(pt,'fuel',V.fuel); P.setF(pt,'maxWt',V.max);
P.set(pt,'PLANE',18,-V.roll); P.set(pt,'PLANE',19,V.roll);
let s=P.serialize(pt);
const n=V.names[0], lo=n.toLowerCase();
s=s.replace('string "ZERO21"\n','string "'+n+'"\n').replace(/string "ZERO21"(\r?\n)/,'string "'+n+'"$1')
   .replace('string "Zero Fighter Type 21 A6M2b"','string "'+V.names[1]+'"').replace('string "ZERO21.PT"','string "'+n+'.PT"')
   .replace('string "zero21.SH"','string "'+lo+'.SH"').replace('string "zero21_s.SH"','string "'+lo+'_s.SH"')
   .replace(':defaultTypeName2\r\n\tstring "T99X2.JT"',':defaultTypeName2\r\n\tstring "'+V.gun2[0]+'"')
   .replace(':defaultTypeName2\n\tstring "T99X2.JT"',':defaultTypeName2\n\tstring "'+V.gun2[0]+'"');
let L=s.split(/\r?\n/), eol=s.includes('\r\n')?'\r\n':'\n';
if(!/dword 19\d\d/.test(L[26])) throw 'year line moved'; L[26]='    dword '+V.year;
const h2=L.findIndex(l=>l.startsWith(';-------- hardpoint 2')); if(!/word 400/.test(L[h2+11])) throw 'hp2 qty line'; L[h2+11]='    word '+V.gun2[1];
s=L.join(eol);
for(const t of [n,V.names[1],n+'.PT',lo+'.SH',lo+'_s.SH',V.gun2[0]]) if(!s.includes('"'+t+'"')) throw 'missing '+t;
fs.writeFileSync(out,s,'latin1'); console.log('wrote',out);
