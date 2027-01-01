// renorm_from_base.cjs BASE.SH EDIT.SH OUT.SH : EDIT = BASE with moved vertices (same layout). Recompute FC normal+plane point
// and F6 vertex normals of everything touching a moved vertex, parsing BASE (whose normals still match its geometry).
const S=require(require('path').join(__dirname,'..','..','a7','core.cjs')),fs=require('fs');
const [,,baseF,editF,outF]=process.argv;
const base=new Uint8Array(fs.readFileSync(baseF)), ed=new Uint8Array(fs.readFileSync(editF));
const M=S.parseModel(base); const ro=M.pe.ro; const dv=new DataView(ed.buffer,ed.byteOffset+ro);
for(const v of M.verts) v.p=[dv.getInt16(v.at,true),dv.getInt16(v.at+2,true),dv.getInt16(v.at+4,true)];
const {bytes,report}=S.buildFile(M,{});
const out=ed.slice(); let nf=0,n6=0;
const seen=new Set();
for(const f of M.faces){ if(seen.has(f.o)||!f.nrm) continue; seen.add(f.o); const L=f.small?9:12;
  for(let k=0;k<L;k++){ const a=ro+f.o+5+k; if(out[a]!==bytes[a]){out[a]=bytes[a];} } nf++; }
for(const r of M.f6){ for(let k=4;k<7;k++){ out[ro+r.o+k]=bytes[ro+r.o+k]; } n6++; }
fs.writeFileSync(outF,out); console.log(JSON.stringify(report),'faces',nf,'f6',n6,'parsed faces',seen.size);
