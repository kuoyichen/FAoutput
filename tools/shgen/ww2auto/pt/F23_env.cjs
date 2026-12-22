// YF-23 flight envelope (Kuoyi 2026-12-22: "上網找 YF-23 的包絡線 調整一下 使其與 F22 有差別").  make.sh runs
// pt/NAME_env.cjs IN OUT on the built PT when it exists (F23 keeps the F-22 family flight model otherwise).
// Sources: Wikipedia "Northrop YF-23" specifications: max speed Mach 2.2 at altitude, supercruise Mach 1.43 (PAV-1) /
// 1.72 (PAV-2), ceiling 65,000 ft, g limit +7.1 (highest tested); "stealthier and faster, but less agile than the YF-22"
// (no thrust vectoring on the real aircraft; Kuoyi wants the F-22's TV kept, SH TV=True).
// vs F22.PT: 1G top M2.2 (2,130 fps) instead of 2,344 fps, low-altitude dash 1,340 fps instead of 1,564, ceiling
// 65,000 ft instead of 68,000, G limit 7 (blocks 8 / 9 empty: FA's G limit 0x452140 finds no 8 G envelope), high-G
// corner speeds higher (stall base 200 fps x sqrt(G) instead of F-22 ~150), so it turns wider than the F-22.
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
const CEIL=65000, GMAX=7, KT=1.68781;
const TD=287;                                    // landing-feel rule (jets): 1G minimum at 0 ft = 170 kt touchdown
const LOW1=[[0,TD],[13000,305],[26000,345],[39000,440],[50000,600],[58000,800],[CEIL,1060]];
const VS=[[0,200],[13000,240],[26000,300],[39000,400],[50000,560],[58000,760],[CEIL,1000]];     // stall, G >= 2 / < 0
const HIGH=[[0,1340],[10000,1450],[20000,1600],[30000,1800],[36000,1980],[45000,2130],[52000,2110],[58000,1850],[CEIL,1060]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
// highest altitude each G is available (sustained-turn ceiling; F22.PT: 2 61000, 3 51500, 4 46000, 5 40000, 6 33000,
// 7 29000): the YF-23 runs out of turn sooner above 4 G (less agile)
const TOP={'-4':22000,'-3':30000,'-2':44000,'-1':60000,2:60000,3:50000,4:43000,5:36000,6:30000,7:25000};
const HF={5:0.95,6:0.9,7:0.85,'-2':0.95,'-3':0.9,'-4':0.85};
function env(n){
  if(n>GMAX) return null;
  const lo=n===1?(h=>lerp(LOW1,h)):(h=>lerp(VS,h)*(n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.5)));
  const hi=h=>lerp(HIGH,h)*(HF[n]??1);
  if(lo(0)>hi(0)) return null;
  let top=0; for(let h=0;h<=CEIL;h+=50) if(lo(h)<=hi(h)) top=h;
  const cap=TOP[n]!==undefined && top>TOP[n]; if(cap) top=TOP[n];
  const alts=[0,13000,26000,39000,50000,58000].filter(a=>a<top-1500);
  const pts=alts.map(a=>[Math.round(lo(a)),a]);
  if(cap) pts.push([Math.round(lo(top)),top],[Math.round(hi(top)),top]);        // flat top (F22.PT style)
  else pts.push([Math.round((lo(top)+hi(top))/2),top]);
  [52000,45000,36000,30000,20000,10000,0].filter(a=>a<top-1500).forEach(a=>pts.push([Math.round(hi(a)),a]));
  const ai=alts.length;
  let si=0; pts.forEach((p,i)=>{ if(i>ai && p[0]>=pts[si][0]) si=i; }); if(si<=ai) si=pts.length-1;
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:si,pts};   // altIdx = index of the (first) top point
}
P.envList(pt).forEach((e,gi)=>{
  let v=env(e.g);                               // every block kept: FA indexes blocks by g - PLANE[2]
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};   // empty (pt_envfix fix makes it safe)
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v);
  console.log(e.g,v.n,v.altIdx,v.spdIdx,JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
// landing feel (Kuoyi STANDING RULE 2026-12-06, jets): HUD flight path sinks from 220 kt
P.set(pt,'PLANE',31,Math.round(220*KT)-TD); P.set(pt,'PLANE',32,15);
console.log('PLANE[31]',P.get(pt,'PLANE',31),'PLANE[32]',P.get(pt,'PLANE',32));
P.set(pt,'OBJ',48,CEIL); console.log('maxAlt',P.get(pt,'OBJ',48));
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1');
