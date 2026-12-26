// A-4 PTs (A4M.PT / A4E.PT, both use a4.SH): parked pitch PLANE[65] (groundPitch) for the shortened gear
// usage: node a4_pts.cjs IN.PT OUT.PT [pitch]
const r = require('../../pt_core.js'), fs = require('fs'); const P = globalThis.PTCore || r;
const [, , inF, outF, pS] = process.argv;
const pt = P.parse(fs.readFileSync(inF, 'latin1'));
console.log('groundPitch', P.getF(pt, 'groundPitch'), '->', +(pS || 7));
P.setF(pt, 'groundPitch', +(pS || 7));
fs.writeFileSync(outF, P.serialize(pt), 'latin1');
