// F6F-5 performance for F6F.PT (Kuoyi 2026-12-06). Keeps everything else (his HUD, hardpoints) untouched.
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync('/home/user/FAoutput/tools/pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const src=fs.readFileSync(process.argv[2],'latin1'); const pt=P.parse(src);
// 1G envelope (fps, ft): clean stall 145 fps (99 mph) at SL, 380 mph (557 fps) at 23,400 ft,
// 330 mph SL with WEP (484 fps), service ceiling 37,300 ft
const LOW=[[0,145],[10000,165],[20000,192],[28000,228],[33000,268],[36000,320],[37300,400]];
const HIGH=[[0,484],[6000,505],[12000,520],[18000,540],[23400,557],[28000,545],[32000,520],[35000,490],[37300,400]];
const lerp=(T,h)=>{ if(h<=T[0][0])return T[0][1]; for(let i=1;i<T.length;i++) if(h<=T[i][0]){const[a,va]=T[i-1],[b,vb]=T[i];return va+(vb-va)*(h-a)/(b-a);} return T[T.length-1][1]; };
const HF={1:1,2:1,3:1,4:1,5:0.97,6:0.94,7:0.9,'-1':1,'-2':0.95,'-3':0.9};
function env(n){
  const k=n>0?Math.sqrt(n):(n<0?1.25*Math.sqrt(-n):0.75);   // inverted wing lifts worse
  const lo=h=>lerp(LOW,h)*k, hi=h=>lerp(HIGH,h)*(HF[n]??1);
  let top=0; for(let h=0;h<=37300;h+=50) if(lo(h)<=hi(h)) top=h;
  if(lo(0)>hi(0)) return null;
  const alts=[0,10000,20000,28000,33000,36000].filter(a=>a<top-1500);
  const pts=alts.map(a=>[Math.round(lo(a)),a]); const peak=[Math.round((lo(top)+hi(top))/2),top]; pts.push(peak);
  const hal=[35000,32000,28000,23400,18000,12000,6000,0].filter(a=>a<top-1500);
  hal.forEach(a=>pts.push([Math.round(hi(a)),a]));
  let si=0; pts.forEach((p,i)=>{ if(i>alts.length && p[0]>=pts[si][0]) si=i; }); if(si<=alts.length) si=pts.length-1;
  return {g:n,n:pts.length,altIdx:alts.length,spdIdx:si,pts};
}
P.envList(pt).forEach((e,gi)=>{
  let v = (e.g>=-3 && e.g<=7) ? env(e.g) : null;
  if(!v) v={g:e.g,n:e.n,altIdx:-1,spdIdx:-1,pts:e.pts.map(()=>[0,0])};
  while(v.pts.length<20) v.pts.push([0,0]);
  P.setEnv(pt,gi,v);
  console.log(e.g, v.n, v.altIdx, v.spdIdx, JSON.stringify(v.pts.slice(0,v.altIdx<0?0:v.n)));
});
const S=(k,v)=>{P.setF(pt,k,v); console.log(k,'=',P.getF(pt,k));};
S('vneSL',400); S('vne36',400);           // knots in pt_core (stored fps 587): dive limit above the 380 mph level max
S('thrMil',5400); S('thrAB',0);           // R-2800-10W 2,000 hp (2,200 hp WEP): ~3,000 ft/min at 12,600 lb
S('emptyWt',11100);                       // 9,238 lb empty + pilot, oil, 2,400 rds -> 12,600 lb gross with 250 gal
S('fuel',1500);                           // 250 US gal
S('maxWt',15415);
P.set(pt,'PLANE',18,-90); P.set(pt,'PLANE',19,90);   // roll rate ~90 deg/s (was -130/100)
console.log('roll',P.get(pt,'PLANE',18),P.get(pt,'PLANE',19));
P.set(pt,'OBJ',48,37000); console.log('maxAlt',P.get(pt,'OBJ',48));   // AI ceiling = service ceiling 37,300 ft
fs.writeFileSync(process.argv[3], P.serialize(pt), 'latin1');
