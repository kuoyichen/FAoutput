// BF109F4 flight model (Kuoyi 2026-12-10: "tune ceiling, power, weight, envelopes + landing feel; it is a boom-and-zoom
// fighter, so dive and climb must be fast"). Usage: node bf109_fm.cjs IN.PT OUT.PT   [env THR=lb CD=n to experiment]
// Real Bf 109 F-4 (DB 601E): empty 2,382 kg, standard 2,890 kg (6,370 lb) with 400 l (670 lb) fuel, 522 km/h SL,
// 570 km/h at 2,000 m, 635 km/h at 6,000 m, climb 19.5 m/s SL / 14.9 m/s at 6,000 m, ceiling 11,600 m, stall ~160 km/h,
// dive limit 850 km/h.
// FA (skill/FA_flight_model.MD, tools/fa_flight_model.js): speed is clamped to the 1 G envelope max at the current
// altitude, so a plane can never dive faster than that edge. B&Z: the 1 G (and low-G) envelope max is the DIVE limit
// (~1.4 x level speed, under Mach 0.8), and Cd is raised so level flight tops out at the real level speed.
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
const KMH=0.9113;   // km/h -> fps
// 1 G low edge (stall, fps) and high edge (dive limit, fps) by altitude (ft); ceiling 38,000 ft (11,600 m)
const LOW=[[0,146],[10000,168],[20000,200],[26000,228],[30000,255],[34000,295],[36000,335],[38000,420]];
const HIGH=[[0,680],[6560,740],[13000,790],[19700,845],[26000,815],[30000,770],[32800,735],[36000,610],[38000,420]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
// high-speed edge of each G block as a fraction of the dive limit: the 109 keeps its G well at speed (B&Z)
const HF={1:1,2:1,3:1,4:0.97,5:0.93,6:0.88,7:0.82,0:1,'-1':1,'-2':0.9,'-3':0.8};
const TOP=38000;
function env(n){
  const k=n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.75);
  const lo=h=>lerp(LOW,h)*k, hi=h=>lerp(HIGH,h)*(HF[n]??1);
  let top=0; for(let h=0;h<=TOP;h+=50) if(lo(h)<=hi(h)) top=h;
  if(lo(0)>hi(0)) return null;
  const alts=[0,10000,20000,26000,30000,34000,36000].filter(a=>a<top-1000);
  const pts=alts.map(a=>[Math.round(lo(a)),a]); pts.push([Math.round((lo(top)+hi(top))/2),top]);
  [36000,32800,30000,26000,19700,13000,6560,0].filter(a=>a<top-1000).forEach(a=>pts.push([Math.round(hi(a)),a]));
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:pts.length-1,pts};
}
if(P.get(pt,'PLANE',2)!==-4||P.get(pt,'PLANE',3)!==9) throw 'gMin/gMax must stay -4/9 (envelope blocks -4..9)';
P.envList(pt).forEach((e,gi)=>{
  let v=(e.g>=-3&&e.g<=7)?env(e.g):null;
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v); console.log('G',e.g,JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
const S=(k,v)=>{P.setF(pt,k,v); console.log(k,'=',P.getF(pt,k));}, PL=(i,v)=>{P.set(pt,'PLANE',i,v); console.log('PLANE['+i+'] =',v);};
S('thrMil',+(process.env.THR||2900)); S('thrAB',0);   // DB 601E 1,350 PS: FA climb ~4,000 ft/min SL at 6,370 lb (B&Z: fast climb)
S('emptyWt',5700);                    // 2,382 kg empty + pilot, oil, coolant, ammo (standard 2,890 kg minus fuel)
S('fuel',670);                        // 400 l B4
S('maxWt',10000);                     // real 3,189 kg max; FA stores (drop tank, rocket pods) are heavier
PL(4,760); PL(5,920);                 // Vne SL / 36,000 ft just over the dive limit (over Vne: no thrust, 1.5 x drag)
PL(83,+(process.env.CD||470));        // Cd: level top speed ~0.7 x dive limit
PL(84,55);                            // G drag (was 40): high wing loading, B&Z not turn-fight
PL(18,-110); PL(19,110);              // roll 110 deg/s
PL(20,300); PL(21,500);               // roll accel / decel
PL(24,8); PL(25,8);                   // G onset / offset
PL(8,73); PL(9,73);                   // speed accel / decel caps (fps/s) unchanged: a vertical dive adds 32 fps/s
PL(93,20); PL(94,20);                 // full load cuts G / roll by 20 %
PL(91,20);                            // store / fuel Cd increase at full load
PL(31,44);                            // landing feel, slow plane rule: sink from 1.3 x stall (146 fps -> 190 fps = 112 kt)
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1'); console.log('wrote',process.argv[3]);
