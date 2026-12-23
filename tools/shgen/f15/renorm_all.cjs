// recompute FC normal + plane point for faces whose stored plane is off (normal cos<0.97 or a vertex > TOL from the plane)
const S=require('./core.cjs'),fs=require('fs');
const [,,inF,outF,tolS]=process.argv; const TOL=+(tolS||0.75);
const u8=new Uint8Array(fs.readFileSync(inF)); const M=S.parseModel(u8);
const out=u8.slice(); const c=out.subarray(M.pe.ro,M.pe.ro+M.pe.vs); const dv=new DataView(c.buffer,c.byteOffset,c.byteLength);
const seen=new Set(); const isSub=vid=>M.subs.includes(M.bufs[M.verts[vid].buf]); let fixed=0; const log=[];
for(const f of M.faces){ if(seen.has(f.o)||!f.nrm) continue; seen.add(f.o); if(f.refs.some(r=>isSub(r[0]))) continue;
  const pts=f.refs.map(r=>M.verts[r[0]].p.map(Math.round)); const n=S.faNormal(pts); if(!n) continue;
  const sn=[dv.getInt16(f.o+5,true),dv.getInt16(f.o+7,true),dv.getInt16(f.o+9,true)].map(x=>x/32767);
  const sp=f.small?[dv.getInt8(f.o+11),dv.getInt8(f.o+12),dv.getInt8(f.o+13)]:[dv.getInt16(f.o+11,true),dv.getInt16(f.o+13,true),dv.getInt16(f.o+15,true)];
  const Q=pts.map(p=>[p[0],p[2],p[1]]);
  const cos=n[0]*sn[0]+n[1]*sn[1]+n[2]*sn[2];
  const dmax=Math.max(...Q.map(q=>Math.abs((q[0]-sp[0])*n[0]+(q[1]-sp[1])*n[1]+(q[2]-sp[2])*n[2])));
  if(cos>0.97 && dmax<=TOL) continue;
  if(cos<0){ log.push('FLIP? face '+f.o.toString(16)+' cos '+cos.toFixed(2)); }
  let pt=Q.find(q=>!f.small||q.every(x=>Math.abs(x)<=127));
  if(!pt){ log.push('skip small '+f.o.toString(16)); continue; }
  n.map(x=>Math.round(x*32767)).forEach((x,j)=>dv.setInt16(f.o+5+2*j,x,true));
  pt.forEach((x,j)=>f.small?dv.setInt8(f.o+11+j,x):dv.setInt16(f.o+11+2*j,x,true));
  fixed++; log.push(`fix ${f.o.toString(16)} lod ${f.lod} cos ${cos.toFixed(2)} d ${dmax.toFixed(1)}`);
}
fs.writeFileSync(outF,out); console.log(log.join('\n')); console.log('fixed',fixed);
