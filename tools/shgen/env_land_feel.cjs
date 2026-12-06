// General landing-feel rule (Kuoyi 2026-12-06, approved on SU30MKM_28, F-104 style):
// FA touches down where lift reaches 0 = the 1G envelope's minimum speed, and sinks from (min + min(min,146)) down to it.
// So: 1G minimum at 0 ft = wanted touchdown speed (default 170 kt = 287 fps), PLANE[31] = HUD-sink start (default 220 kt = 371 fps) - that.
// Later low-speed points of the 1G block are raised if they would fall below it. Usage: node env_land_feel.cjs in.PT out.PT [tdKt] [sinkKt]
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const [,,inF,outF,td,sk]=process.argv;const KT=1.68781;const TD=Math.round((+td||170)*KT),SINK=Math.round((+sk||220)*KT);
const pt=P.parse(fs.readFileSync(inF,'latin1'));const L=P.envList(pt);
if(P.get(pt,'PLANE',2)!==L[0].g||P.get(pt,'PLANE',3)!==L[L.length-1].g) throw `gMin/gMax ${P.get(pt,'PLANE',2)}/${P.get(pt,'PLANE',3)} != envelope blocks ${L[0].g}..${L[L.length-1].g}`;
L.forEach((e,gi)=>{ if(e.g!==1) return; const pts=e.pts.map(q=>[...q]); console.log('G1 before',JSON.stringify(pts.slice(0,e.altIdx+1)));
  pts[0][0]=TD; for(let k=1;k<e.altIdx;k++) if(pts[k][0]<pts[k-1][0]) pts[k][0]=pts[k-1][0]+Math.round((pts[k][1]-pts[k-1][1])/1000*1.5);
  P.setEnv(pt,gi,{...e,pts}); console.log('G1 after ',JSON.stringify(pts.slice(0,e.altIdx+1))); });
P.set(pt,'PLANE',31,SINK-TD); console.log('PLANE[31]',SINK-TD,'PLANE[32]',P.get(pt,'PLANE',32));
fs.writeFileSync(outF,P.serialize(pt),'latin1');
