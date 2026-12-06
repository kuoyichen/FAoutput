// F-35B (F35B.PT) from Kuoyi's tuned F-35A (ASTOVL_3.PT = official ASTOVL.PT, landing feel + real numbers):
// STOVL flags/nozzle range like the stock JSF STOVL (ASTOVLF.PT: planeFlags $71, vec 0/-95/100), real F-35B data.
const fs=require('fs'); require('/home/user/FAoutput/tools/pt_core.js'); const C=globalThis.PTCore;
const [src,out]=process.argv.slice(2);
const pt=C.parse(fs.readFileSync(src,'latin1'));
const NEW={emptyWt:32300, fuel:13500, maxWt:60000, thrMil:27000, thrAB:41000, fuelMil:4, fuelAB:22, gMax:7, maxAlt:50000,
           vecUp:0, vecDown:-95, vecSpd:100};
for (const [k,v] of Object.entries(NEW)) { const b=C.getF(pt,k); C.setF(pt,k,v); if(b!==v) console.log(k,b,'->',v); }
console.log('planeFlags', C.get(pt,'PLANE',0).toString(16), '-> 71'); C.set(pt,'PLANE',0,0x71);
for (const i of [24,25]) { console.log('PLANE',i,C.get(pt,'PLANE',i),'-> 7'); C.set(pt,'PLANE',i,7); }
// gun: the B's centreline GAU-22 pod holds 220 rounds (A internal 180)
console.log('hp3 qty', pt.hp[3].qty, '-> 220'); pt.hp[3].qty=220;
let s=C.serialize(pt);
const eol=s.includes('\r\n')?'\r\n':'\n'; let L=s.split(eol);
for (const g of [9,8]) {   // PLANE[3] gMax 7 must equal the last envelope block
  const a=L.findIndex(l=>l.startsWith(';--- envelope for G = '+g)); let b=a+1;
  while(b<L.length && !L[b].startsWith(';---')) b++;
  console.log('removed G',g,'lines',a,b); L.splice(a,b-a);
}
s=L.join(eol)
 .replace('string "F-35A"'+eol, 'string "F-35B"'+eol).replace('string "F-35A Lightning II"', 'string "F-35B Lightning II"')
 .replace('string "ASTOVL.PT"', 'string "F35B.PT"').replace('string "f35a.SH"', 'string "f35b.SH"');
fs.writeFileSync(out,s,'latin1');
const q=C.parse(fs.readFileSync(out,'latin1')); console.log('blocks', C.envList(q).map(e=>e.g).join(','), 'gMin/gMax', C.getF(q,'gMin'), C.getF(q,'gMax'), 'crlf', s.includes('\r\n'));
