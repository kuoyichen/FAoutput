// A-7A / A-7D / A-7E PTs from Kuoyi's A7.PT (Kuoyi 2026-12-27: "遊戲中有三架A-7 型號不同 A D E 依據歷史調整 動力 升限
// 包絡線 與不同的武器配置，注意武器掛點最大重量，翼下以對地武器為主" + "還有降落感").
// All three use a7.SH, so every variant keeps Kuoyi's 9 hardpoints (positions = the SH's drawn pylons / stores).
// History (Wikipedia LTV A-7, vought.org spec sheets, aircraftinformation.info A-7A, warbirdsresourcegroup A-7D):
//   A-7A TF30-P-6 11,350 lbf, empty 15,105, max 34,500 lb, fuel 10,200 lb, 2x Colt Mk 12 20 mm, 591 kt SL / 508 kt 13,000 ft
//   A-7D TF41-A-1 14,250 lbf, empty 19,792, max 42,000, fuel 9,263, M61, ~595 kt SL, ceiling 42,000
//   A-7E TF41-A-2 15,000 lbf, empty 19,127, max 42,000, fuel 8,697, M61, 600 kt SL, ceiling 42,000
//   stations (all versions): fuselage 500 lb (AIM-9 only), inboard wing 2,500 lb, middle + outboard 3,500 lb.
//   PT max weight = pair limit (2 x station + 200, Kuoyi's auto-weight rule) / 100.
// Thrust = real x 1.5 (Kuoyi 2026-12-27 "推力不足 飛不起來": with the landing-feel 1G 0 ft min of 287 fps a loaded
// take-off run took 4,700-5,400 ft in tools/fa_flight_model.js; x1.5 gives ~3,000-3,400 ft, like the F-18).
// Landing feel (standing rule, jets): 1G 0 ft min 287 fps (170 kt), PLANE[31] = 371 - 287 (sink from 220 kt).
// usage: node a7_variants.cjs KUOYI_A7.PT STOCK_A7D.PT STOCK_A7V.PT OUTDIR
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const [,,KF,DF,AF,OUT]=process.argv;
const rd=f=>P.parse(fs.readFileSync(f,'latin1'));
const KT=1.68781;
const HPW={4:12,5:52,6:72,7:72};
const V={
  A7:{stock:null,names:['A-7E','A- 7E Corsair II','A7.PT'],thr:22500,empty:19127,maxWt:42000,fuel:8697,year:1969,
      spd:alt=>1013/1020,
      types:{3:['M61.JT',1000],4:['AIM9M.JT',2],5:['F350.GAS',2],6:['MK84.JT',2],7:['AGM88.JT',2]}},
  A7D:{stock:DF,names:['A-7D','A- 7D Corsair II','A7D.PT'],thr:21400,empty:19792,maxWt:42000,fuel:9263,year:1970,
      spd:alt=>1004/1020,ecm:{2:'AV8.ECM',8:'F18.ECM'},
      types:{3:['M61.JT',1000],4:['AIM9D.JT',2],5:['F350.GAS',2],6:['MK82.JT',2],7:['AGM65D.JT',2]}},
  A7V:{stock:AF,names:['A-7A','A- 7A Corsair II','A7V.PT'],thr:17000,empty:15105,maxWt:34500,fuel:10200,year:1967,
      // 997 fps (591 kt) at SL falling to 0.90 of the A-7E line from 13,000 ft (585 mph at 13,000 ft)
      spd:alt=>Math.min(1,alt/13000)*(0.90-0.977)+0.977,ecm:{2:'F4.ECM',8:'F104.ECM'},
      types:{3:['20MM_4.JT',680],4:['AIM9B.JT',2],5:['F350.GAS',2],6:['MK20.JT',2],7:['LAU10.JT',2]}},
};
// stock fields kept per variant (identity, sounds, flags, damage, fuel flow)
const KEEP_OBJ=[4,10,12,16,17,20,27,61,62], KEEP_PLANE=[0,30,80];
for(const [name,v] of Object.entries(V)){
  const pt=rd(KF);
  if(v.stock){const s=rd(v.stock);for(const k of KEEP_OBJ)P.set(pt,'OBJ',k,P.get(s,'OBJ',k));for(const k of KEEP_PLANE)P.set(pt,'PLANE',k,P.get(s,'PLANE',k));}
  v.names.forEach((n,i)=>P.setStr(pt,'ot_names',i,n));
  P.setF(pt,'year',v.year);P.setF(pt,'emptyWt',v.empty);P.setF(pt,'maxWt',v.maxWt);P.setF(pt,'fuel',v.fuel);
  P.setF(pt,'thrMil',v.thr);
  // envelope: high-speed edge (points after the top-left corner) scaled by spd(alt); low-speed edge kept
  const L=P.envList(pt);
  L.forEach((e,gi)=>{const pts=e.pts.map(q=>[...q]);
    for(let k=e.altIdx+1;k<e.n;k++)pts[k][0]=Math.round(e.pts[k][0]*v.spd(e.pts[k][1]));
    for(let k=e.altIdx+1;k<e.n;k++)if(pts[k][0]<=pts[e.altIdx][0])throw name+' env G'+e.g+' collapsed';
    if(e.g===1){pts[0][0]=Math.round(170*KT);}
    P.setEnv(pt,gi,{...e,pts});});
  P.set(pt,'PLANE',31,Math.round(220*KT)-Math.round(170*KT));P.set(pt,'PLANE',32,15);
  for(const [k,w] of Object.entries(HPW))pt.hp[k].wt=w;
  for(const [k,[t,q]] of Object.entries(v.types)){pt.hp[k].type=t;pt.hp[k].qty=q;}
  for(const [k,t] of Object.entries(v.ecm||{}))pt.hp[k].type=t;
  pt.hp[3].flags=8;               // pilot gun = primary
  fs.writeFileSync(OUT+'/'+name+'.PT',P.serialize(pt),'latin1');
  const E=P.envList(pt).find(e=>e.g===1);
  console.log(name,v.names[0],'thrust',v.thr,'empty',v.empty,'max',v.maxWt,'fuel',v.fuel,'1G',JSON.stringify(E.pts.slice(0,E.n)));
}
