// usage: node survey_json.cjs IN.SH OUT.json  -> moving C4 targets + body vertices (model frame, nearest LOD)
const fs=require('fs');const {survey}=require('./states.cjs');
const [fn,out]=process.argv.slice(2);const u8=new Uint8Array(fs.readFileSync(fn));
const {O,m}=survey(u8);
const T=[];
for(const e of m.values()) if(e.ctl||e.fold){
  const rest=e.rots.ai?e.rots.ai.split(',').map(Number):[0,0,0];
  const mv=[0,1,2].filter(k=>new Set(Object.values(e.rots).map(s=>s.split(',')[k])).size>1);
  T.push({c4:e.at,parent:e.parent,pos:e.pos,rest,moving:mv,ctl:e.ctl,fold:e.fold,nf:e.nf});
}
const R=O.ai;const body=[];
// all vertices loaded at top level (inst 0)
for(const b of R.bufs) if(b.inst===0){ /* positions from file */ }
const P=require('./flow.cjs');
const pe=P.pe(u8);const code=pe.secs.find(s=>s.name==='CODE');const c=u8.subarray(code.ro);
const h=a=>(c[a]|c[a+1]<<8)<<16>>16;
for(const b of R.bufs) if(b.inst===0) for(let k=0;k<b.n;k++){const q=b.o+6+6*k;body.push([h(q),h(q+2),h(q+4)]);}
fs.writeFileSync(out,JSON.stringify({targets:T,body}));
console.log(fn,T.length,'targets',body.length,'body verts');
