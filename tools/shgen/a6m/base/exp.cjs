const S=require('./core.cjs'),fs=require('fs');
const M=S.parseModel(new Uint8Array(fs.readFileSync(process.argv[2])));
const gear=process.argv[4]!=='up';
const P=S.polys(M,{on:{_PLgearDown:gear?1:0}});
fs.writeFileSync(process.argv[3],JSON.stringify(P.map(p=>({P:p.pts,uv:p.uv||null,col:p.col,fl:p.face.fl,o:p.face.o,lod:p.face.lod}))));
console.log(P.length);
