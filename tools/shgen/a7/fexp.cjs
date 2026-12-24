const S=require('../../sh_editor_core.js'),fs=require('fs');
const M=S.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));
S.placeParts(M,{vars:S.varsFor(M,{_PLgearDown:1})});
const out=M.faces.map(f=>({o:f.o,fl:f.fl,col:f.col,lod:f.lod,uv:f.uv||null,P:f.refs.map(r=>S.worldOf(M,r[0],r[1])),vids:f.refs.map(r=>r[0]),buf:M.verts[f.refs[0][0]].buf,uvAt:f.uvAt,end:f.end}));
fs.writeFileSync(process.argv[3],JSON.stringify(out));
