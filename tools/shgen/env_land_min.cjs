// General rule (Kuoyi 2026-12-06): after setting a real envelope, the 1G envelope's 0 ft minimum speed = F14.PT's (270 fps)
// for landing speed feel. Usage: node env_land_min.cjs in.PT out.PT [fps]
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const [,,inF,outF,v]=process.argv;const MIN=+(v||270);const pt=P.parse(fs.readFileSync(inF,'latin1'));
P.envList(pt).forEach((e,gi)=>{ if(e.g!==1) return; const pts=e.pts.map(p=>[...p]); const i=pts.findIndex((p,k)=>k<e.altIdx+1&&p[1]===0);
  if(i<0) throw 'no 0 ft min point'; console.log('G1 0 ft min',pts[i][0],'->',MIN); pts[i][0]=MIN;
  P.setEnv(pt,gi,{g:e.g,n:e.n,altIdx:e.altIdx,spdIdx:e.spdIdx,pts}); });
fs.writeFileSync(outF,P.serialize(pt),'latin1');
