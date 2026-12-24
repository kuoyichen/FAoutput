const S=require('../../sh_editor_core.js'),fs=require('fs');
const M=S.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));
fs.writeFileSync(process.argv[3],JSON.stringify({verts:M.verts.map(v=>({id:v.id,buf:v.buf,at:v.at,p:v.p})),bufs:M.bufs.map(b=>({id:b.id,o:b.o,n:b.n,slot:b.slot,lod:b.lod,sub:M.subs.includes(b),alias:b.alias})),
 faces:M.faces.map(f=>({o:f.o,fl:f.fl,col:f.col,uv:f.uv||null,vids:f.refs.map(r=>r[0]),lod:f.lod,end:f.end,uvAt:f.uvAt}))}));
