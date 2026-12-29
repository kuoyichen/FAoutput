// F-16 family PT tune: engine, weights, ceiling (compress envelope above 36,000 ft), AI maxAlt.
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname+'/../../../../pt_core.js','utf8'),ctx);const P=ctx.PTCore;
const [,,inF,outF,empty,fuel,mil,ab,ceil]=process.argv;
const t=fs.readFileSync(inF,'latin1');const pt=P.parse(t);
const S=(s,i,v)=>{if(v!=='-')P.set(pt,s,i,+v)};
S('OBJ',35,empty);S('PLANE',82,fuel);S('PLANE',73,mil);S('PLANE',74,ab);
const C=+ceil, B=36000, L=P.envList(pt), top0=L.find(e=>e.g===1).pts[L.find(e=>e.g===1).altIdx][1];
const k=(C-B)/(top0-B);
L.forEach((e,gi)=>{const pts=e.pts.map(q=>[q[0],q[1]>B?Math.round((B+(q[1]-B)*k)/100)*100:q[1]]);P.setEnv(pt,gi,{...e,pts});});
P.set(pt,'OBJ',48,C);
const o=P.serialize(pt); if(t.includes('\r\n')&&!o.includes('\r\n')) throw 'eol lost';
fs.writeFileSync(outF,o,'latin1');
