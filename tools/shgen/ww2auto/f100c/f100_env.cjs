// F-100C PT: afterburner thrust + flight envelope from the real aircraft + landing feel (Kuoyi 2026-12-26 "推後燃器沒反應
// 應該是PT中沒設到後燃器推力，順便調整包絡線與降落感").
// The ww2auto PT (ww2_pt.cjs, WWII model) fits one thrust from the climb rate and writes PLANE[74] (AB) = 0, so the AB
// key did nothing.  Sources: aero-web.org F-100C spec (J57-P-21, A/B 16,000 lb; max 920 mph; climb 21,600 ft/min;
// ceiling 49,100 ft; empty 19,270 / gross 26,636 / max 36,549 lb); J57-P-21 dry 10,200 lb.
// Thrust: the climb-fitted 32,643 (the real 21,600 ft/min climb is an AB figure) becomes PLANE[74] AB; PLANE[73] MIL =
// 32,643 x 10,200 / 16,000 = 20,810 (same dry/AB ratio as the real engine).
// Envelope (real level speeds, envelope = real / r): 1G top 1,350 fps (920 mph, M1.39) at 35,000 ft, sea level 1,200 fps (822 mph 1955 low-level record),
// ceiling 49,100 ft; G blocks -3..7 rebuilt (real limit +7.33), dummy -4 / 8 blocks kept (block count unchanged).
// Landing feel (STANDING RULE 2026-12-06, high-speed jet): 1G minimum at 0 ft = 287 fps, PLANE[31] = 84, PLANE[32] = 15.
// usage: node f100_env.cjs IN.PT OUT.PT
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
const CEIL=49100, KT=1.68781, TD=287, AB=32643, MIL=Math.round(AB*10200/16000);
const LOW1=[[0,TD],[15000,350],[30000,470],[40000,640],[46000,820],[CEIL,1000]];
const VS=[[0,253],[15000,310],[30000,420],[40000,560],[46000,720],[CEIL,900]];           // clean stall at 1 g (~150 kt)
// FA level top speed = r x envelope max, r = 1 / (0.5 + Cd/512) (ww2_pt.cjs, FA_flight_model 5.5/5.6): envelope = real / r
const REAL=[[0,1200],[10000,1230],[20000,1270],[30000,1320],[35000,1350],[40000,1330],[45000,1240],[CEIL,1000]];
const RK=0.5+P.get(pt,'PLANE',83)/512, HIGH=REAL.map(([a,v])=>[a,Math.round(v*RK)]);
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const TOP={'-3':38000,'-2':43000,'-1':47000,0:CEIL,2:47000,3:44000,4:41000,5:37000,6:32000,7:26000};   // highest altitude each G is held
const HF={6:0.95,7:0.9,'-3':0.85,'-2':0.9};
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
const GMIN=P.get(pt,'PLANE',2), L=P.envList(pt);
if(GMIN!==-4 || L.length!==13) throw 'expected blocks -4..8';
L.forEach((e,gi)=>{ const g=GMIN+gi; if(g<-3||g>7) return; const v=env(g); while(v.pts.length<20) v.pts.push([0,0]); P.setEnv(pt,gi,v);
  console.log(g,v.n,v.altIdx,v.spdIdx,JSON.stringify(v.pts.slice(0,v.n))); });
P.set(pt,'PLANE',73,MIL); P.set(pt,'PLANE',74,AB);
P.set(pt,'PLANE',31,Math.round(220*KT)-TD); P.set(pt,'PLANE',32,15);
P.set(pt,'OBJ',48,CEIL);
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1');
console.log('r',(1/RK).toFixed(3),'thrust MIL',MIL,'AB',AB,'PLANE[2..5]',[2,3,4,5].map(i=>P.get(pt,'PLANE',i)),'PLANE[31,32]',P.get(pt,'PLANE',31),P.get(pt,'PLANE',32));
