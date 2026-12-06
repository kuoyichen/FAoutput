// Su-30MKM real performance for SU30MKM.PT (Kuoyi 2026-12-06). Keeps everything else (HUD, hardpoints) untouched.
// Sources: Wikipedia "Sukhoi Su-30MKI" specifications (Su-30MKM = same airframe/engines) and "Saturn AL-31" (AL-31FP).
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
// 1G envelope (fps, ft): min flying speed ~200 km/h (185 fps) at SL; max 1,350 km/h (M1.09, 1,230 fps) at SL,
// M2.0 (1,936 fps) at 36,000-45,000 ft; service ceiling 17,300 m (56,800 ft)
const CEIL=56800;
// SU30MKM_28: _27 (Vs 230) touched down at ~135 kt = Vs, so touchdown happens at the 1G minimum -> 287 fps (170 kt). SU30MKM_27 (Kuoyi: settle onto the runway at ~170 kt): FA lift (0x47C980) = V / (Vs + min(Vs,146)) below that speed,
// 0 below Vs, steady sink ~ 64 x (1 - lift) fps. Real stall 185 floats until ~110 kt; Vs 230 gives ~15 fps (3 deg glide) at 170 kt.
const LOW=[[0,287],[13000,305],[26000,340],[39000,430],[48000,600],[54000,800],[CEIL,1000]];
const HIGH=[[0,1230],[10000,1360],[20000,1560],[30000,1780],[36000,1936],[45000,1936],[50000,1850],[54000,1500],[CEIL,1000]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const HF={8:0.95,9:0.9,'-2':0.95,'-3':0.9,'-4':0.85};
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
  let v=(e.g>=-4 && e.g<=9)?env(e.g):null;          // every block filled: FA indexes blocks by g - PLANE[2]
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v);
  console.log(e.g,v.n,v.altIdx,v.spdIdx,JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
const S=(k,v)=>{P.setF(pt,k,v); console.log(k,'=',P.getF(pt,k));};
// gMin/gMax must stay equal to the first/last envelope block (-4 / 9): FA.EXE 0x49D200 finds the block for G as
// (G - PLANE[2]) * 128 and ignores each block's own G word. (SU30MKM_19..23 set gMin -3 -> every lookup one block off.)
S('gMin',P.envList(pt)[0].g); S('gMax',P.envList(pt).slice(-1)[0].g);
S('vneSL',729); S('vne36',1147);          // knots: 1,350 km/h at SL, M2.0 at altitude
S('thrMil',34260); S('thrAB',55120);      // 2 x AL-31FP: 74.5 kN (17,130 lbf) dry, 122.6 kN (27,560 lbf) AB
S('emptyWt',41200);                       // 18,400 kg empty + 2 crew, oil, 150 rds 30 mm
S('fuel',21250);                          // 9,640 kg internal
S('maxWt',85540);                         // 38,800 kg max takeoff
// Landing feel with the REAL envelope (Kuoyi 2026-12-06, SU30MKM_25): the HUD flight-path dot starts sinking below the
// nose at 200 kt like the F-14: FA 0x476DAF sinks the path by PLANE[32] deg x (PLANE[31] - (V - Vs1G)) / PLANE[31],
// so PLANE[31] = sink-start speed - Vs1G(0 ft). Sink start 220 kt (_26; _25 was 200 kt).
const SINK_AT=Math.round(220*1.68781), vs0=LOW[0][1];   // Kuoyi: sink starts at 220 kt (371 fps)
P.set(pt,'PLANE',31,SINK_AT-vs0); P.set(pt,'PLANE',32,15); console.log('lowAlpha',P.get(pt,'PLANE',31),P.get(pt,'PLANE',32));
P.set(pt,'OBJ',48,56000); console.log('maxAlt',P.get(pt,'OBJ',48));   // AI ceiling = service ceiling
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1');
