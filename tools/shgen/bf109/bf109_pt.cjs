// BF109F4.PT = PT/F51.PT with the names, shape and stance changed for the procedural Bf 109F-4/Trop
// (thread "Build Bf 109F-4 Trop from F51.SH", 2026-12-05).
//  * ot_names "Bf 109F" / "Bf 109F-4/Trop" / "BF109F4.PT", shape "bf109f4.SH" (shadow f26_s.SH kept)
//  * PLANE[65] parked pitch 12 deg: main wheel bottoms 5.3 ft and tail wheel bottom 1.0 ft below the thrust line,
//    19.2 ft apart -> atan(4.3 / 19.2) = 12.5 deg (taildragger sits nose-up)
//  * cockpit eye (x, up, fwd) at the pilot's head: s 12.0 ft, 2.2 ft above the thrust line, origin s 10 -> up 7, fwd -6
// Flight model numbers are F51.PT's (not tuned yet).  Usage: node bf109_pt.cjs PT/F51.PT OUT.PT
const fs = require('fs'); require('../../pt_core.js'); const P = globalThis.PTCore || require('../../pt_core.js');
const [src, out] = process.argv.slice(2);
const pt = P.parse(fs.readFileSync(src, 'latin1'));
const L = pt.lines;
const rep = (from, to) => { const i = L.findIndex(l => l.includes(from)); if (i < 0) throw new Error(from); L[i] = L[i].replace(from, to); };
rep('string "F-51D"', 'string "Bf 109F"');
rep('string "F-  51D Mustang"', 'string "Bf 109F-4/Trop"');
rep('string "F51.PT"', 'string "BF109F4.PT"');
rep('string "f51.SH"', 'string "bf109f4.SH"');
P.set(pt, 'PLANE', 65, 12);
const eye = L.findIndex(l => /ptr hudName/.test(l));
L[eye - 2] = L[eye - 2].replace(/word -?\d+/, 'word 7'); L[eye - 1] = L[eye - 1].replace(/word -?\d+/, 'word -6');
fs.writeFileSync(out, P.serialize(pt), 'latin1');
console.log('wrote', out);
