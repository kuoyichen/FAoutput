const S=require('../../sh_editor_core.js'),fs=require('fs');
const [,,inF,mapF,outF]=process.argv;
const M=S.parseModel(new Uint8Array(fs.readFileSync(inF)));const map=JSON.parse(fs.readFileSync(mapF));
for(const v of M.verts){const q=map[v.id]; if(q) v.p=q.slice();}
const r=S.buildFile(M);fs.writeFileSync(outF,r.bytes);console.log(JSON.stringify(r.report));
