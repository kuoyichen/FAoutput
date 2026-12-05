// M33.PT = PT/F51.PT with the names, shape and stance changed for the procedural Macchi M.33 flying boat
// (thread "Build Macchi M.33 flying boat", 2026-12-05).
//  * ot_names "M.33" / "Macchi M.33" / "M33.PT", shape "m33.SH" (shadow f26_s.SH kept)
//  * PLANE[65] parked pitch 0: a flying boat rests level on its keel (no landing gear)
//  * cockpit eye (x, up, fwd) at the pilot's head: s 4.6 m, 1.45 m above the keel; origin s 2.9 m, 1.0 m -> up 5, fwd -17
// Flight model numbers are F51.PT's (not tuned yet).  Usage: node m33_pt.cjs PT/F51.PT OUT.PT
const fs = require('fs'); require('../../pt_core.js'); const P = globalThis.PTCore || require('../../pt_core.js');
const [src, out] = process.argv.slice(2);
const pt = P.parse(fs.readFileSync(src, 'latin1'));
const L = pt.lines;
const rep = (from, to) => { const i = L.findIndex(l => l.includes(from)); if (i < 0) throw new Error(from); L[i] = L[i].replace(from, to); };
rep('string "F-51D"', 'string "M.33"');
rep('string "F-  51D Mustang"', 'string "Macchi M.33"');
rep('string "F51.PT"', 'string "M33.PT"');
rep('string "f51.SH"', 'string "m33.SH"');
P.set(pt, 'PLANE', 65, 0);
const eye = L.findIndex(l => /ptr hudName/.test(l));
L[eye - 2] = L[eye - 2].replace(/word -?\d+/, 'word 5'); L[eye - 1] = L[eye - 1].replace(/word -?\d+/, 'word -17');
fs.writeFileSync(out, P.serialize(pt), 'latin1');
console.log('wrote', out);
