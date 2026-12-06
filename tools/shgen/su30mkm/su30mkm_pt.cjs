// Su-30MKM real performance for SU30MKM.PT (Kuoyi 2026-12-06). Keeps everything else (HUD, hardpoints) untouched.
// Sources: Wikipedia "Sukhoi Su-30MKI" specifications (Su-30MKM = same airframe/engines) and "Saturn AL-31" (AL-31FP).
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
// 1G envelope (fps, ft): min flying speed ~200 km/h (185 fps) at SL; max 1,350 km/h (M1.09, 1,230 fps) at SL,
// M2.0 (1,936 fps) at 36,000-45,000 ft; service ceiling 17,300 m (56,800 ft)
const CEIL=56800;
const LOW=[[0,185],[13000,225],[26000,300],[39000,430],[48000,600],[54000,800],[CEIL,1000]];
const HIGH=[[0,1230],[10000,1360],[20000,1560],[30000,1780],[36000,1936],[45000,1936],[50000,1850],[54000,1500],[CEIL,1000]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const HF={8:0.95,9:0.9,'-2':0.95,'-3':0.9};
function env(n){
  const k=n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.75);
  const lo=h=>lerp(LOW,h)*k, hi=h=>lerp(HIGH,h)*(HF[n]??1);
  if(lo(0)>hi(0)) return null;
  let top=0; for(let h=0;h<=CEIL;h+=50) if(lo(h)<=hi(h)) top=h;
  const alts=[0,13000,26000,39000,48000,54000].filter(a=>a<top-1500);
  const pts=alts.map(a=>[Math.round(lo(a)),a]); pts.push([Math.round((lo(top)+hi(top))/2),top]);
  [50000,45000,36000,30000,20000,10000,0].filter(a=>a<top-1500).forEach(a=>pts.push([Math.round(hi(a)),a]));
  let si=0; pts.forEach((p,i)=>{ if(i>alts.length && p[0]>=pts[si][0]) si=i; }); if(si<=alts.length) si=pts.length-1;
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:si,pts};
}
P.envList(pt).forEach((e,gi)=>{
  let v=(e.g>=-3 && e.g<=9)?env(e.g):null;
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v);
  console.log(e.g,v.n,v.altIdx,v.spdIdx,JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
const S=(k,v)=>{P.setF(pt,k,v); console.log(k,'=',P.getF(pt,k));};
S('gMin',-3); S('gMax',9);                // +9 / -3 g
S('vneSL',729); S('vne36',1147);          // knots: 1,350 km/h at SL, M2.0 at altitude
S('thrMil',34260); S('thrAB',55120);      // 2 x AL-31FP: 74.5 kN (17,130 lbf) dry, 122.6 kN (27,560 lbf) AB
S('emptyWt',41200);                       // 18,400 kg empty + 2 crew, oil, 150 rds 30 mm
S('fuel',21250);                          // 9,640 kg internal
S('maxWt',85540);                         // 38,800 kg max takeoff
P.set(pt,'OBJ',48,56000); console.log('maxAlt',P.get(pt,'OBJ',48));   // AI ceiling = service ceiling
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1');
