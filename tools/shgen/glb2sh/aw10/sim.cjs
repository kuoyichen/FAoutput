const fs=require('fs'); const src=fs.readFileSync('tools/pt_core.js','utf8');
const m={exports:{}}; (new Function('module','exports','window',src))(m,m.exports,{}); const P=m.exports;
const fm={exports:{}}; (new Function('module','exports','window',fs.readFileSync('tools/fa_flight_model.js','utf8')))(fm,fm.exports,undefined); const F=fm.exports;
for (const f of process.argv.slice(2)) {
  const pt=P.parse(fs.readFileSync(f,'latin1')); const p=F.params(P,pt);
  for (const [alt,ab] of [[0,false],[0,true],[20000,false],[36000,true]]) {
    const s=F.create(p,{V:300,thr:1}); s.fuel=p.fuel/2;
    for(let t=0;t<400;t+=0.05) F.step(p,s,{pitch:0,roll:0,yaw:0,thr:1,ab},0.05,alt);
    console.log(f.split('/').pop(), 'alt',alt, ab?'AB ':'MIL', Math.round(s.V),'fps', Math.round(s.V*0.5925),'kt');
  }
}
