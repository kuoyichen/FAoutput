// Short-nose F-4s (F4J/X/B/D/G): nose back to the FACTORY coordinates (Kuoyi 2026-12-25 "將短機頭的機鼻部分改回原廠的
// 座標位置", long noses unchanged).  Input F4J_4.SH (f4j_morph nose droop + chin, renormals, flap/stab order), output the
// same file with the 84 morphed nose vertices, the plane points/normals of the faces that use them copied back from the
// factory F4J.SH (git 5213ae4:SH/F4J.SH), then faces > 14 deg off their winding plane renormalled (as F4J_1 did).
// usage: node f4j_stock_nose.cjs FACTORY_F4J.SH F4J_4.SH OUT.SH
const S=require('./f15/core.cjs'),fs=require('fs');
const [,,stockF,curF,outF]=process.argv;
const st=fs.readFileSync(stockF),A=S.parseModel(new Uint8Array(st)),out=Buffer.from(fs.readFileSync(curF)),B=S.parseModel(new Uint8Array(out));
if(A.verts.length!==B.verts.length) throw 'vertex lists differ';
const moved=new Set();
A.verts.forEach((a,i)=>{const v=B.verts[i]; if(a.buf!==v.buf||a.at!==v.at) throw 'vertex layout differs';
  if(a.p.join()!==v.p.join()){ if(v.p[1]<=50) throw 'non-nose vertex differs '+v.id; st.copy(out,B.pe.ro+v.at,A.pe.ro+a.at,A.pe.ro+a.at+6); moved.add(v.id);}});
const fa=new Map(A.faces.map(f=>[f.o,f])),seen=new Set(); let nf=0;
for(const f of B.faces){ if(seen.has(f.o)||!f.nrm) continue; seen.add(f.o); const a=fa.get(f.o);
  if(!a||!a.nrm||a.refs.map(r=>r[0]).join()!==f.refs.map(r=>r[0]).join()) continue;
  if(!f.refs.some(r=>moved.has(B.verts[r[0]].id))) continue;
  const len=6+(f.small?3:6); st.copy(out,B.pe.ro+f.o+5,A.pe.ro+a.o+5,A.pe.ro+a.o+5+len); nf++; }
// renormal (F4J_1 renorm.cjs): FC faces in the world-coordinate buffers whose stored normal is > 14 deg off
const M=S.parseModel(new Uint8Array(out)),c=out.subarray(M.pe.ro,M.pe.ro+M.pe.vs),dv=new DataView(c.buffer,c.byteOffset,c.byteLength);
const WORLD=new Set([0,1,2,3,20,22,23]); let nr=0; seen.clear();
for(const f of M.faces){ if(seen.has(f.o)||!f.nrm) continue; seen.add(f.o); if(!WORLD.has(M.verts[f.refs[0][0]].buf)) continue;
  const P=f.refs.map(r=>M.verts[r[0]].p),g=S.faNormal(P); if(!g) continue;
  const s=f.nrm.map(x=>x/32767); if(s[0]*g[0]+s[1]*g[1]+s[2]*g[2]>=0.97) continue;
  const q=P[0],pt=[q[0],q[2],q[1]]; if(f.small&&pt.some(x=>Math.abs(x)>127)) continue;
  g.forEach((x,j)=>dv.setInt16(f.o+5+2*j,Math.round(x*32767),true));
  pt.forEach((x,j)=>f.small?dv.setInt8(f.o+11+j,x):dv.setInt16(f.o+11+2*j,x,true)); nr++; }
fs.writeFileSync(outF,out); console.log(`${outF}: ${moved.size} nose verts + ${nf} faces back to factory, ${nr} renormalled`);
