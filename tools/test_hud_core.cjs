// node tools/test_hud_core.cjs [dir-with-.HUD-and-~PIC-files...]
// Checks hud_core.js: fields do not overlap, every .HUD round-trips byte-identical, edits land on the
// right bytes, and every HUD PIC found decodes. Default dirs: HUD/ (repo).
const fs = require("fs"), path = require("path");
require("./hud_core.js"); const H = globalThis.FAHUD;
let bad = 0; const fail = m => { bad++; console.log("FAIL", m); };
// 1. field layout
const used = new Map();
for (const f of H.FIELDS) for (let i = 0; i < H.SIZE[f.t]; i++) {
  const o = f.o + i; if (used.has(o)) fail(`${f.k} overlaps ${used.get(o)} at ${o.toString(16)}`); used.set(o, f.k);
  if (o >= 0x2BB) fail(`${f.k} past the record`);
}
const dirs = process.argv.slice(2).length ? process.argv.slice(2) : [path.join(__dirname, "..", "HUD")];
let nh = 0, np = 0;
for (const d of dirs) for (const fn of fs.readdirSync(d)) {
  const p = path.join(d, fn), u8 = new Uint8Array(fs.readFileSync(p));
  if (/\.HUD$/i.test(fn)) {
    nh++;
    const h = H.parseHUD(u8, fn);
    for (const f of H.FIELDS) h.set(f, h.get(f));            // write every field back
    if (Buffer.compare(Buffer.from(h.bytes()), Buffer.from(u8))) fail(fn + ": round trip changed bytes");
    const h2 = H.parseHUD(u8, fn); h2.set("py_s2", 73); h2.set("art_s", "~test");
    const o = h2.codeOff; const dv = new DataView(h2.u8.buffer);
    if (dv.getInt16(o + 0x1D3, true) !== 73) fail(fn + ": py_s2 not at CODE+0x1D3");
    if (String.fromCharCode(...h2.u8.subarray(o + 0x1B, o + 0x20)) !== "~test" || h2.u8[o + 0x20] !== 0) fail(fn + ": art_s write");
    let diff = 0; for (let i = 0; i < u8.length; i++) if (u8[i] !== h2.u8[i]) diff++;
    if (diff > 13 + 2) fail(fn + `: edit touched ${diff} bytes`);
  } else if (/^~.*\.PIC$/i.test(fn)) {
    np++;
    try { const p2 = H.parsePIC(u8, fn); if (!p2.mask.some(v => v)) console.log("note", fn, "has no opaque pixels"); }
    catch (e) { fail(fn + ": " + e.message); }
  }
}
console.log(`${H.FIELDS.length} fields, ${nh} HUD files, ${np} HUD PICs checked`);
console.log(bad ? `RESULT: ${bad} FAILED` : "RESULT: PASSED"); process.exit(bad ? 1 : 0);
