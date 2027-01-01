const fs=require('fs'); const src=fs.readFileSync('tools/pt_core.js','utf8');
const m={exports:{}}; (new Function('module','exports','window',src))(m,m.exports,{}); const P=m.exports;
const [inp,out]=process.argv.slice(2);
const pt=P.parse(fs.readFileSync(inp,'latin1'));
const S=(k,v)=>P.set(pt,'PLANE',k,v), G=k=>P.get(pt,'PLANE',k);
const fuel0=G(82), maxw0=G(145);
const set={2:-4,3:9, 4:1613,5:2198,                 // G range = envelope blocks; Vne = F-16
  6:-146, 8:146, 9:146,                            // fwd: 2x heli backwards speed and accel/decel
  10:-292,11:292,12:14,13:14,                      // side 2x
  14:-292,15:292,16:146,17:146,                    // vertical 2x (climb / descent)
  18:-270,19:270,20:362,21:724,                    // roll = F-16 (~2x heli)
  24:12,25:12,                                     // G onset/offset 2x heli
  34:-4,35:4,36:4,37:12,38:20,40:10,               // rudder 2x heli
  41:-180,42:180,43:260,44:300,45:-180,46:180,47:260,48:300,49:-180,50:180,51:260,52:300,
  73:26280, 74:77300,                              // MIL = Ka-52 (MIL top ~400 kt), AB -> F-16 1G Vmax
  75:60,76:120, 82:fuel0*2, 84:90, 145:maxw0+fuel0};
for (const k in set) S(+k,set[k]);
fs.writeFileSync(out,P.serialize(pt),'latin1');
const pl=[];for(let k=0;k<146;k++)pl.push(P.get(P.parse(fs.readFileSync(out,'latin1')),'PLANE',k)); console.log(JSON.stringify(pl));
