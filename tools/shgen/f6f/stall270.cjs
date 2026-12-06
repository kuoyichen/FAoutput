// Kuoyi rule 2026-12-06: 1G envelope minimum speed at 0 ft = F14.PT's (270 fps) for landing speed feel.
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync('/home/user/FAoutput/tools/pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[2],'latin1'));
const F14=P.parse(fs.readFileSync(process.argv[3],'latin1')); const v0=P.envList(F14).find(e=>e.g===1).pts[0][0];
P.envList(pt).forEach((e,gi)=>{ if(e.g!==1) return;
  const pts=e.pts.map(p=>p.slice()); const old=pts[0][0];
  // low side 0..altIdx-1: raise to v0 at 0 ft, keep the rise with altitude, stay below the peak
  for(let i=0;i<e.altIdx;i++){ const f=pts[i][1]/pts[e.altIdx][1]; pts[i][0]=Math.max(pts[i][0], Math.round(v0+(pts[e.altIdx][0]-v0)*f*f*0.6)); }
  for(let i=1;i<e.altIdx;i++) pts[i][0]=Math.max(pts[i][0],pts[i-1][0]+5);
  P.setEnv(pt,gi,{g:e.g,n:e.n,altIdx:e.altIdx,spdIdx:e.spdIdx,pts});
  console.log('1G low side',old,'->',JSON.stringify(pts.slice(0,e.altIdx+1)));
});
fs.writeFileSync(process.argv[4],P.serialize(pt),'latin1');
