// ZERO21 flight model (Kuoyi 2026-12-10: "tune power, weight, envelope and landing feel from this PT; the Zero must be
// very nimble, but not at high speed"). Usage: node zero21_fm.cjs IN.PT OUT.PT
// FA (skill/FA_flight_model.MD): stick commands G up to the envelope limit at the current speed, pitch rate
// q = (n-1)*2500/V, roll rate is a constant PT value (only cut below 2 x stall). So "sluggish at high speed" is built
// into the envelopes: the high-G blocks end well below Vmax (A6M2 elevator grew very heavy above ~250 kt).
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
// A6M2 1G envelope (fps, ft): stall ~70 kt clean (118 fps), 288 kt (486 fps) at 14,930 ft, ~245 kt SL (414 fps), ceiling 32,800 ft
const LOW=[[0,118],[10000,135],[20000,160],[26000,190],[30000,225],[32000,270],[32800,330]];
const HIGH=[[0,414],[6000,440],[10000,462],[14930,486],[20000,475],[25000,450],[29000,415],[31500,370],[32800,330]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
// high-speed edge of each G block as a fraction of Vmax(alt): 2.5 G left at top speed, 4 G at ~225 kt, 6 G only below ~200 kt
const HF={1:1,2:1,3:0.98,4:0.94,5:0.88,6:0.82,7:0.78,'-1':0.95,'-2':0.85,'-3':0.75};
const TOP=32800;
function env(n){
  const k=n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.75);
  const lo=h=>lerp(LOW,h)*k, hi=h=>lerp(HIGH,h)*(HF[n]??1);
  let top=0; for(let h=0;h<=TOP;h+=50) if(lo(h)<=hi(h)) top=h;
  if(lo(0)>hi(0)) return null;
  const alts=[0,10000,20000,26000,30000].filter(a=>a<top-1500);
  const pts=alts.map(a=>[Math.round(lo(a)),a]); pts.push([Math.round((lo(top)+hi(top))/2),top]);
  [31500,29000,25000,20000,14930,10000,6000,0].filter(a=>a<top-1500).forEach(a=>pts.push([Math.round(hi(a)),a]));
  let si=0; pts.forEach((p,i)=>{ if(i>alts.length && p[0]>=pts[si][0]) si=i; }); if(si<=alts.length) si=pts.length-1;
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:si,pts};
}
if(P.get(pt,'PLANE',2)!==-4||P.get(pt,'PLANE',3)!==8) throw 'gMin/gMax must stay -4/8 (envelope blocks -4..8)';
P.envList(pt).forEach((e,gi)=>{
  let v=(e.g>=-3&&e.g<=7)?env(e.g):null;
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v); console.log('G',e.g,JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
const S=(k,v)=>{P.setF(pt,k,v); console.log(k,'=',P.getF(pt,k));}, PL=(i,v)=>{P.set(pt,'PLANE',i,v); console.log('PLANE['+i+'] =',v);};
S('thrMil',2600); S('thrAB',0);       // Sakae 12, 940 hp: ~2,600 lb static; FA climb ~3,300 ft/min at 4,930 lb (real ~3,100-3,500)
S('emptyWt',4100);                    // 3,704 lb empty + pilot, oil, ammo
S('fuel',830);                        // 518 l internal
S('maxWt',6900);                      // real overload 6,164 lb; FA's stores are heavier (MK-82 500 lb vs real 60 kg bombs):
                                      // 4,100 + 830 + 2 x MK-82 + 490 l tank must still load
PL(83,256);                           // Cd: drag = thrust at Vmax (FA balance)
PL(84,40);                            // G drag (was 50): low wing loading, sustains ~3.2 G at 150 kt
PL(18,-90); PL(19,90);                // roll 90 deg/s (FA cannot lower roll rate with speed, only below 2 x stall)
PL(20,360); PL(21,600);               // roll accel (was 245): snappy
PL(24,10); PL(25,10);                 // G onset / offset (was 8)
PL(93,20); PL(94,20);                 // full load cuts G / roll by 20 % (was 29): internal fuel alone counts as load
PL(91,15);                            // store / fuel Cd increase at full load (was 30): full internal fuel alone (30 % load) no longer costs top speed
PL(31,35);                            // landing feel, slow plane rule: sink from 1.3 x stall (118 fps -> 153 fps = 91 kt)
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1'); console.log('wrote',process.argv[3]);
