// General landing-feel rule (Kuoyi 2026-12-06). Apply it whenever a PT envelope is tuned to the real aircraft.
// FA touches down where lift reaches 0 = the 1G envelope's minimum speed at 0 ft, and the HUD flight path
// starts sinking below the nose PLANE[31] fps above that minimum (PLANE[32] deg at most).
//
// HIGH-SPEED JETS (default, approved on SU30MKM_28, F14_1, F18_1; F-104 style):
//   1G minimum at 0 ft = touchdown speed (default 170 kt = 287 fps), PLANE[31] = sink start (default 220 kt) - that.
//   Later low-speed points of the 1G block are raised if they would fall below it.
//   node env_land_feel.cjs in.PT out.PT [tdKt] [sinkKt]
//
// SLOW / PROP PLANES (approved on F6F_19): keep the REAL stall envelope (a 170 kt stall can't be reached off the
//   catapult, which caps speed at 293 fps) and only set PLANE[31] so the sink starts at ratio x stall (default 1.3).
//   node env_land_feel.cjs in.PT out.PT slow [ratio]
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const [,,inF,outF,a3,a4]=process.argv;const KT=1.68781;
if(!inF||!outF){console.log('usage: node env_land_feel.cjs in.PT out.PT [tdKt sinkKt | slow [ratio]]');process.exit(1);}
const pt=P.parse(fs.readFileSync(inF,'latin1'));const L=P.envList(pt);
if(P.get(pt,'PLANE',2)!==L[0].g||P.get(pt,'PLANE',3)!==L[L.length-1].g) throw `gMin/gMax ${P.get(pt,'PLANE',2)}/${P.get(pt,'PLANE',3)} != envelope blocks ${L[0].g}..${L[L.length-1].g}`;
const gi1=L.findIndex(e=>e.g===1); if(gi1<0) throw 'no 1G envelope block';
const e1=L[gi1];
if(a3==='slow'){
  const ratio=+a4||1.3, vs=e1.pts[0][0], p31=Math.round(vs*(ratio-1));
  console.log(`slow plane: 1G min ${vs} fps (${(vs/KT).toFixed(0)} kt) kept, sink from ${((vs+p31)/KT).toFixed(0)} kt`);
  P.set(pt,'PLANE',31,p31); console.log('PLANE[31]',p31,'PLANE[32]',P.get(pt,'PLANE',32));
}else{
  const TD=Math.round((+a3||170)*KT),SINK=Math.round((+a4||220)*KT);
  const pts=e1.pts.map(q=>[...q]); console.log('G1 before',JSON.stringify(pts.slice(0,e1.altIdx+1)));
  pts[0][0]=TD; for(let k=1;k<e1.altIdx;k++) if(pts[k][0]<pts[k-1][0]) pts[k][0]=pts[k-1][0]+Math.round((pts[k][1]-pts[k-1][1])/1000*1.5);
  P.setEnv(pt,gi1,{...e1,pts}); console.log('G1 after ',JSON.stringify(pts.slice(0,e1.altIdx+1)));
  P.set(pt,'PLANE',31,SINK-TD); console.log('PLANE[31]',SINK-TD,'PLANE[32]',P.get(pt,'PLANE',32));
}
fs.writeFileSync(outF,P.serialize(pt),'latin1');
