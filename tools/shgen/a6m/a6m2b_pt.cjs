// A6M2B.PT = Kuoyi's F6F.PT (F6F_14 + his HUD) turned into the A6M2b Zero Model 21 (thread "Build A6M2b Zero Model 21",
// 2026-12-06): names / shape, no external stores (hardpoints 2-4 dropped; sensor + gun kept, gun = 20 mm, 120 rds),
// parked pitch 11 deg, A6M2 performance.  Usage: node a6m2b_pt.cjs F6F.PT OUT.PT [BASE]
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync('/home/user/FAoutput/tools/pt_core.js','utf8'),ctx);const P=ctx.PTCore;
let src=fs.readFileSync(process.argv[2],'latin1');
const rep=(a,b)=>{ if(!src.includes(a)) throw new Error(a); src=src.replace(a,b); };
// ZERO21 (Kuoyi 2026-12-09): optional 3rd arg = base name (ZERO21 -> ZERO21.PT, zero21.SH, ZERO21.HUD cockpit)
const BN=(process.argv[4]||'A6M2B').toUpperCase();
rep('string "F6F"','string "'+BN+'"');
rep('string "F 6F Hellcat"','string "A6M2b Zero 21"');
rep('string "F6F.PT"','string "'+BN+'.PT"');
rep('string "f6f.SH"','string "'+BN.toLowerCase()+'.SH"');
if(BN!=='A6M2B') rep('string "F6F.HUD"','string "'+BN+'.HUD"');
// hardpoints: keep 0 (sensor) and 1 (gun)
src=src.replace(/byte 5(\r?\n\s*ptr hards)/,'byte 2$1');
const a=src.indexOf(';-------- hardpoint 2'), b=src.indexOf(':env');
if(a<0||b<0) throw new Error('hardpoints'); src=src.slice(0,a)+src.slice(b);
src=src.replace(/:defaultTypeName2\r?\n\s*string "[^"]*"\r?\n/,'').replace(/:defaultTypeName3\r?\n\s*string "[^"]*"\r?\n/,'');
// gun station: 2 x Type 99 20 mm, 60 rds each
src=src.replace(/(ptr defaultTypeName1\r?\n\s*byte \d+\r?\n\s*word )\d+/,'$1120');
const pt=P.parse(src);
// 1G envelope (fps, ft): stall ~70 kt clean (118 fps), 288 kt (486 fps) at 14,930 ft, ~245 kt SL (414 fps), ceiling 32,800 ft
const LOW=[[0,118],[10000,135],[20000,160],[26000,190],[30000,225],[32000,270],[32800,330]];
const HIGH=[[0,414],[6000,440],[10000,462],[14930,486],[20000,475],[25000,450],[29000,415],[31500,370],[32800,330]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const HF={1:1,2:1,3:1,4:1,5:0.97,6:0.94,7:0.9,'-1':1,'-2':0.95,'-3':0.9};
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
P.envList(pt).forEach((e,gi)=>{
  let v=(e.g>=-3&&e.g<=7)?env(e.g):null;
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v); console.log(e.g,v.n,JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
const S=(k,v)=>{P.setF(pt,k,v); console.log(k,'=',P.getF(pt,k));};
S('vneSL',360); S('vne36',360);     // knots: A6M2 dive limit ~ 340-360 kt
S('thrMil',2600); S('thrAB',0);     // Sakae 12, 940 hp: ~2,600 lb static, ~3,000 ft/min at 5,300 lb
S('emptyWt',4100);                  // 3,704 lb empty + pilot, oil, ammo
S('fuel',830);                      // 518 l internal
S('maxWt',6164);
P.set(pt,'PLANE',18,-80); P.set(pt,'PLANE',19,80);   // roll ~80 deg/s at low speed
P.set(pt,'PLANE',65,11);            // parked pitch (main tyres -16.7 at fwd 17, tail wheel at fwd -50)
P.set(pt,'OBJ',48,32800);
fs.writeFileSync(process.argv[3],P.serialize(pt),'latin1'); console.log('wrote',process.argv[3]);
