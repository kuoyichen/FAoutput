// F-101A flight envelope from the real aircraft + landing feel (Kuoyi 2026-12-25 "依照實機調整包絡線 降落感調整").
// Sources: NMUSAF fact sheet "McDonnell F-101A and C" (max 1,070 mph, cruise 550 mph at 35,000 ft, service ceiling
// 50,300 ft, 2 x J57-P-13 10,200 / 15,000 lbf); Wikipedia "McDonnell F-101 Voodoo" (F-101A max Mach 1.52, airframe
// limited to 6.33 g; F-101C 7.33 g).  The PT came from F101B.PT (Mach 1.65 top, 58,400 ft, blocks -3..5).
// Now: 1G top 1,475 fps (M1.52) at 35,000 ft, sea-level dash 1,120 fps, ceiling 50,300 ft, G blocks -2..6 (same block
// count, so the PT size is unchanged; +6 g from the 6.33 g limit, -2 g instead of -3), weak high-altitude turn.
// Landing feel (STANDING RULE 2026-12-06, high-speed jet): 1G minimum at 0 ft = 287 fps (170 kt touchdown),
// PLANE[31] = 371 - 287 = 84 (HUD flight path sinks from 220 kt), PLANE[32] = 15.
// usage: node f101_env.cjs IN.PT OUT.PT
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const src=fs.readFileSync(process.argv[2],'latin1'); const pt=P.parse(src);
const CEIL=50300, GMIN=-2, GMAX=6, KT=1.68781, TD=287;
const LOW1=[[0,TD],[15000,360],[30000,500],[40000,700],[46000,900],[CEIL,1150]];
const VS=[[0,250],[15000,310],[30000,430],[40000,600],[46000,800],[CEIL,1100]];          // clean stall at 1 g
const HIGH=[[0,1120],[10000,1180],[20000,1280],[30000,1400],[35000,1475],[40000,1460],[45000,1380],[CEIL,1150]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const TOP={'-2':30000,'-1':45000,0:CEIL,2:46000,3:38000,4:30000,5:24000,6:18000};          // highest altitude each G is held
const HF={5:0.95,6:0.9,'-2':0.9};
function env(n){
  const lo=n===1?(h=>lerp(LOW1,h)):(h=>lerp(VS,h)*(n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.8)));
  const hi=h=>lerp(HIGH,h)*(HF[n]??1);
  let top=0; for(let h=0;h<=CEIL;h+=50) if(lo(h)<=hi(h)) top=h;
  const cap=TOP[n]!==undefined && top>TOP[n]; if(cap) top=TOP[n];
  const alts=[0,15000,30000,40000,46000].filter(a=>a<top-1500);
  const pts=alts.map(a=>[Math.round(lo(a)),a]);
  if(cap) pts.push([Math.round(lo(top)),top],[Math.round(hi(top)),top]);
  else pts.push([Math.round((lo(top)+hi(top))/2),top]);
  [45000,40000,35000,30000,20000,10000,0].filter(a=>a<top-1500).forEach(a=>pts.push([Math.round(hi(a)),a]));
  let si=alts.length; pts.forEach((p,i)=>{ if(i>alts.length && p[0]>=pts[si][0]) si=i; });
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:si,pts};
}
const L=P.envList(pt); if(L.length!==GMAX-GMIN+1) throw 'block count';
L.forEach((e,gi)=>{ const v=env(GMIN+gi); while(v.pts.length<20) v.pts.push([0,0]); P.setEnv(pt,gi,v);
  console.log(v.g,v.n,v.altIdx,v.spdIdx,JSON.stringify(v.pts.slice(0,v.n))); });
P.set(pt,'PLANE',2,GMIN); P.set(pt,'PLANE',3,GMAX);
P.set(pt,'PLANE',4,1150);                                   // Vne at sea level above the 1,120 fps dash
P.set(pt,'PLANE',31,Math.round(220*KT)-TD); P.set(pt,'PLANE',32,15);
P.set(pt,'OBJ',48,CEIL);
let out=P.serialize(pt); let k=0;
out=out.replace(/;--- envelope for G = -?\d+/g,()=>';--- envelope for G = '+(GMIN+k++));
fs.writeFileSync(process.argv[3],out,'latin1');
console.log('PLANE[2..5]',[2,3,4,5].map(i=>P.get(pt,'PLANE',i)),'PLANE[31,32]',P.get(pt,'PLANE',31),P.get(pt,'PLANE',32),'maxAlt',CEIL);
