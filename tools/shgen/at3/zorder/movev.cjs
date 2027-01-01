// movev.cjs IN OUT 'x,f,u>x,f,u;...' : move every LOD0 main-buffer (buf 0) vertex at a position (x,fwd,up) to a new one
const S=require(require('path').join(__dirname,'..','..','a7','core.cjs')),fs=require('fs');
const [,,inF,outF,spec]=process.argv; const u8=new Uint8Array(fs.readFileSync(inF)); const M=S.parseModel(u8);
const dv=new DataView(u8.buffer,u8.byteOffset+M.pe.ro);
const moves=spec.split(';').filter(Boolean).map(s=>s.split('>').map(t=>t.split(',').map(Number)));
const b0=M.verts[0].buf; let n=0;
for(const v of M.verts){ if(v.buf!==b0) continue; const p=[dv.getInt16(v.at,true),dv.getInt16(v.at+2,true),dv.getInt16(v.at+4,true)];
  for(const [a,b] of moves) if(p[0]===a[0]&&p[1]===a[1]&&p[2]===a[2]){ b.forEach((x,k)=>dv.setInt16(v.at+2*k,x,true)); n++; console.log('vid',v.id,'at',v.at.toString(16),a.join(','),'->',b.join(',')); }}
fs.writeFileSync(outF,u8); console.log('moved',n);
