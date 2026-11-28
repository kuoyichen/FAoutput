// U2_1.PT = PT/U2.PT with the cockpit eye moved onto the new procedural U2DR.SH (thread "打造擬真 U-2", 2026-11-28).
// Eye (x, up, fwd) in SH units at 3.06 units/ft: pilot head at s 12.8 ft (origin s 31) -> fwd 56, 2.9 ft above the
// fuselage axis -> up 9 (stock U2.PT: up 20, fwd 60 for FA's own smaller-scale U-2R).
// Usage: node u2_pt.cjs PT/U2.PT OUT.PT
const fs = require('fs'); require('../../pt_core.js'); const P = globalThis.PTCore || require('../../pt_core.js');
const [src, out] = process.argv.slice(2);
const pt = P.parse(fs.readFileSync(src, 'latin1'));
const eye = pt.lines.findIndex(l => /ptr hudName/.test(l));
pt.lines[eye - 2] = pt.lines[eye - 2].replace(/word \d+/, 'word 9'); pt.lines[eye - 1] = pt.lines[eye - 1].replace(/word \d+/, 'word 56');
fs.writeFileSync(out, P.serialize(pt), 'latin1');
