// sh_crashfix.js: find and fix SH faces that can crash FA.EXE (port of tools/shgen/sh_crashfix.py).
// Why (found 2026-11-30 from a full crash dump of the Su-27 family, see skill/SH_edit_note.MD):
//   FA.EXE's flat polygon filler 0x4C6ECC pushes eax/ecx/edx/edi for every scanline (0x4C728F) and on a
//   negative-width span (right < left - 1) jumps back to its loop at 0x4C72DA without popping them. The
//   final popal/ret then returns into FA's vertex table and the game crashes (WER c0000005 at
//   FA.EXE+0x1161xx or StackHash). A negative span only happens when the polygon is concave or flipped on
//   screen. FA rounds vertices to a coarse eye-space grid (about 2 model units at mid range), so a face with
//   4+ corners where one corner sits very close to the line through its neighbours (a long thin strip) gets
//   bent concave at some angles. Triangles can't become concave.
// Fix: split each risky face (untextured, 4+ corners, a corner closer than T units to its neighbours' line)
//   into triangles. The face's first bytes become a jump (`38 rel16`, or an F0 trampoline when farther than
//   32 KB) to a new block inserted before the CODE signature; the block holds the triangles (same flags,
//   colour, normal, plane point and vertex slots) and jumps back to the end of the original face.
(function (root) {
"use strict";
const SIG = [1, 2, 3, 2, 1, 2, 3, 2, 1];
const MAX_FILE = 65024;   // the largest SH FA is known to load (F14.SH, F18.SH)

function secsOf(u8) {
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  const pe = dv.getUint32(0x3C, true), ns = dv.getUint16(pe + 6, true), opt = dv.getUint16(pe + 20, true), secs = [];
  for (let i = 0; i < ns; i++) {
    const s = pe + 24 + opt + i * 40;
    secs.push({ hdr: s, name: String.fromCharCode(...u8.subarray(s, s + 8)).replace(/\0.*$/, ""), vs: dv.getUint32(s + 8, true), va: dv.getUint32(s + 12, true), rs: dv.getUint32(s + 16, true), ro: dv.getUint32(s + 20, true) });
  }
  return { dv, pe, secs, code: secs.find(s => s.name === "CODE") };
}
function findSig(c) {
  outer: for (let o = c.length - SIG.length; o >= 0; o--) { for (let k = 0; k < SIG.length; k++) if (c[o + k] !== SIG[k]) continue outer; return o; }
  return -1;
}
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = a => Math.hypot(a[0], a[1], a[2]);

// smallest distance of a corner from the line through its two neighbours
function metric(V) {
  let m = 1e9;
  for (let i = 0; i < V.length; i++) {
    const a = V[(i + V.length - 1) % V.length], b = V[i], c = V[(i + 1) % V.length], ac = sub(c, a), L = len(ac);
    m = Math.min(m, L ? len(cross(sub(b, a), ac)) / L : 0);
  }
  return m;
}
function quality(a, b, c) {
  const ar = len(cross(sub(b, a), sub(c, a))) / 2, s = dot(sub(b, a), sub(b, a)) + dot(sub(c, b), sub(c, b)) + dot(sub(a, c), sub(a, c));
  return s ? 4 * Math.sqrt(3) * ar / s : 0;
}
// fan from the corner that gives the best smallest triangle; every triangle keeps the polygon's winding
function triangulate(V) {
  const n = V.length; let N = [0, 0, 0];
  for (let i = 0; i < n; i++) { const c = cross(V[i], V[(i + 1) % n]); N = [N[0] + c[0], N[1] + c[1], N[2] + c[2]]; }
  let best = null;
  for (let a = 0; a < n; a++) {
    const tris = []; for (let k = 1; k < n - 1; k++) tris.push([a, (a + k) % n, (a + k + 1) % n]);
    let q = 1e9, ok = true;
    for (const t of tris) { if (dot(cross(sub(V[t[1]], V[t[0]]), sub(V[t[2]], V[t[0]])), N) < 0) { ok = false; break; } q = Math.min(q, quality(V[t[0]], V[t[1]], V[t[2]])); }
    if (ok && (!best || q > best.q)) best = { q, tris };
  }
  if (best) return best.tris;
  const tris = []; for (let k = 1; k < n - 1; k++) tris.push([0, k, k + 1]); return tris;
}

// risky faces of a parsed model (SHCore.parseModel); T = distance threshold in model units
function check(M, T = 2) {
  const seen = new Set(), out = [];
  for (const f of M.faces) {
    if (seen.has(f.o)) continue; seen.add(f.o);
    if (f.del || f.n < 4 || (f.fl & 4) || !(f.fl & 0x60) || f.end - f.o < 3) continue;
    const V = f.refs.map(r => M.verts[r[0]].p);
    const m = metric(V);
    if (m < T) out.push({ o: f.o, end: f.end, fl: f.fl, n: f.n, wide: f.wide, idx: f.idx.slice(), idxAt: f.idxAt, col: f.col, m, tris: triangulate(V) });
  }
  return out.sort((a, b) => a.m - b.m);
}

// ---- PE helpers (ports of f18g_growler.grow_vas and sh_subdivide.insert_blocks) ----
function rvaOff(secs, rva) {
  for (const s of secs.slice().sort((a, b) => b.va - a.va)) if (s.va <= rva && rva < s.va + Math.max(s.vs, s.rs)) return s.ro + rva - s.va;
  throw new Error("RVA " + rva.toString(16));
}
function readRelocs(u8, P) {
  const { dv, pe, secs } = P, rdir = pe + 24 + 96 + 40, rva = dv.getUint32(rdir, true), rsz = dv.getUint32(rdir + 4, true), ents = [];
  let p = rvaOff(secs, rva); const end = p + rsz;
  while (p < end) {
    const page = dv.getUint32(p, true), sz = dv.getUint32(p + 4, true); if (sz < 8) break;
    for (let k = 0; k < (sz - 8) / 2; k++) { const e = dv.getUint16(p + 8 + 2 * k, true); if (e >> 12) ents.push([e >> 12, page + (e & 0xFFF)]); }
    p += sz;
  }
  return { ents, rdir, rva, rsz };
}
function relocTable(ents) {
  const pages = new Map();
  for (const [t, r] of ents.slice().sort((a, b) => a[1] - b[1])) { const pg = r & ~0xFFF; if (!pages.has(pg)) pages.set(pg, []); pages.get(pg).push((t << 12) | (r & 0xFFF)); }
  const parts = [];
  for (const [pg, es] of [...pages].sort((a, b) => a[0] - b[0])) {
    if (es.length % 2) es.push(0);
    const b = new Uint8Array(8 + 2 * es.length), dv = new DataView(b.buffer);
    dv.setUint32(0, pg, true); dv.setUint32(4, b.length, true); es.forEach((e, k) => dv.setUint16(8 + 2 * k, e, true)); parts.push(b);
  }
  const out = new Uint8Array(parts.reduce((s, b) => s + b.length, 0)); let o = 0; for (const b of parts) { out.set(b, o); o += b.length; }
  return out;
}
// move every section after CODE up by delta in virtual address (so CODE can grow)
function growVas(u8in, delta) {
  const u8 = u8in.slice(), P = secsOf(u8), { dv, pe, secs, code } = P;
  const lo = Math.min(...secs.filter(s => s.va > code.va).map(s => s.va));
  const R = readRelocs(u8, P);
  for (const [, r] of R.ents) { const o = rvaOff(secs, r), v = dv.getUint32(o, true); if (v >= lo) dv.setUint32(o, v + delta, true); }
  const irva = dv.getUint32(pe + 24 + 96 + 8, true);
  if (irva) {
    let q = rvaOff(secs, irva);
    while (dv.getUint32(q + 12, true)) {
      for (const at of [0, 16]) {
        const th = dv.getUint32(q + at, true); if (!th) continue;
        let t = rvaOff(secs, th);
        for (;;) { const v = dv.getUint32(t, true); if (!v) break; if (!(v & 0x80000000) && v >= lo) dv.setUint32(t, v + delta, true); t += 4; }
      }
      for (let k = 0; k < 5; k++) { const v = dv.getUint32(q + 4 * k, true); if (v >= lo) dv.setUint32(q + 4 * k, v + delta, true); }
      q += 20;
    }
  }
  const tbl = relocTable(R.ents.map(([t, r]) => [t, r >= lo ? r + delta : r]));
  const o = rvaOff(secs, R.rva); u8.fill(0, o, o + R.rsz); u8.set(tbl, o);
  for (let k = 0; k < 16; k++) { const a = pe + 24 + 96 + 8 * k, r = dv.getUint32(a, true); if (r >= lo) dv.setUint32(a, r + delta, true); }
  dv.setUint32(R.rdir + 4, tbl.length, true);
  for (const s of secs) if (s.va >= lo) dv.setUint32(s.hdr + 12, s.va + delta, true);
  dv.setUint32(pe + 24 + 56, dv.getUint32(pe + 24 + 56, true) + delta, true);
  return u8;
}
// insert blob before the CODE signature at `tail`; inner = blob offsets of new absolute dwords, outer = CODE offsets of new absolute dwords
function insertBlocks(u8, cNew, tail, blob, inner, outer) {
  const P = secsOf(u8), { dv, pe, secs, code } = P, L = blob.length;
  const c = new Uint8Array(cNew.length + L); c.set(cNew.subarray(0, tail)); c.set(blob, tail); c.set(cNew.subarray(tail), tail + L);
  const cdv = new DataView(c.buffer), R = readRelocs(u8, P), cut = code.va + tail, cend = code.va + code.vs, ents = [];
  for (let [t, r] of R.ents) {
    if (code.va <= r && r < cend) {
      if (r >= cut) r += L;
      const off = r - code.va, v = cdv.getUint32(off, true);
      if (cut <= v && v < cend) cdv.setUint32(off, v + L, true);
    } else {
      const v = dv.getUint32(rvaOff(secs, r), true);
      if (cut <= v && v < cend) throw new Error("relocation outside CODE points past the signature");
    }
    ents.push([t, r]);
  }
  for (const o of inner) ents.push([3, code.va + tail + o]);
  for (const o of outer) ents.push([3, code.va + o]);
  const tbl = relocTable(ents);
  const rel = secs.find(s => s.name === ".reloc"), falign = dv.getUint32(pe + 24 + 36, true);
  const relNeed = (R.rva - rel.va) + tbl.length; let relRs = rel.rs;
  if (relNeed > rel.rs) {
    const nva = Math.min(...secs.filter(s => s.va > rel.va).map(s => s.va), 2 ** 31);
    if (rel.va + relNeed > nva) throw new Error("relocation table does not fit");
    relRs = Math.ceil(relNeed / falign) * falign;
  }
  const newRs = Math.ceil(c.length / falign) * falign, shift = newRs - code.rs;
  const parts = [u8.subarray(0, code.ro), c, new Uint8Array(newRs - c.length)], newro = {};
  let pos = code.ro + newRs;
  for (const s of secs.slice().sort((a, b) => a.ro - b.ro)) {
    if (s.ro <= code.ro) continue;
    newro[s.name] = pos; parts.push(u8.subarray(s.ro, s.ro + s.rs)); pos += s.rs;
    if (s === rel && relRs > s.rs) { parts.push(new Uint8Array(relRs - s.rs)); pos += relRs - s.rs; }
  }
  const lastEnd = Math.max(...secs.map(s => s.ro + s.rs)); parts.push(u8.subarray(lastEnd));
  const out = new Uint8Array(parts.reduce((s, b) => s + b.length, 0)); { let o = 0; for (const b of parts) { out.set(b, o); o += b.length; } }
  const odv = new DataView(out.buffer);
  odv.setUint32(code.hdr + 8, c.length, true); odv.setUint32(code.hdr + 16, newRs, true);
  for (const s of secs) if (s.ro > code.ro) odv.setUint32(s.hdr + 20, newro[s.name], true);
  if (relRs > rel.rs) { odv.setUint32(rel.hdr + 16, relRs, true); odv.setUint32(rel.hdr + 8, Math.max(rel.vs, relNeed), true); }
  odv.setUint32(pe + 24 + 4, odv.getUint32(pe + 24 + 4, true) + shift, true);
  const relRo = newro[rel.name] + (R.rva - rel.va), clr = Math.max(R.rsz, tbl.length);
  out.fill(0, relRo, relRo + clr); out.set(tbl, relRo); odv.setUint32(R.rdir + 4, tbl.length, true);
  return out;
}
// CODE offset of the do_start_interp thunk (ff 25 <IAT>) after the signature
function findThunk(u8, P, c, tail) {
  const { dv, pe, secs } = P, imp = dv.getUint32(pe + 24 + 96 + 8, true); if (!imp) return -1;
  let q = rvaOff(secs, imp);
  while (dv.getUint32(q + 12, true)) {
    const oft = dv.getUint32(q, true), ft = dv.getUint32(q + 16, true);
    for (let k = 0; ; k++) {
      const e = dv.getUint32(rvaOff(secs, oft || ft) + 4 * k, true); if (!e) break;
      if (!(e & 0x80000000)) { const no = rvaOff(secs, e) + 2; if (String.fromCharCode(...u8.subarray(no, no + 15)) === "do_start_interp") {
        const iat = ft + 4 * k;
        for (let o = tail; o + 6 <= c.length; o++) if (c[o] === 0xFF && c[o + 1] === 0x25 && new DataView(c.buffer, c.byteOffset).getUint32(o + 2, true) === iat) return o;
        return -1; } }
    }
    q += 20;
  }
  return -1;
}

// split the given risky faces (from check) into triangles; returns { bytes, fixed, skipped }
function fix(u8in, faces) {
  let u8 = u8in.slice(), P = secsOf(u8);
  if (!faces.length) return { bytes: u8, fixed: 0, skipped: 0 };
  const per = f => f.tris.length * (1 + (f.idxAt - f.o) + 3 * (f.wide ? 2 : 1)) + 13;
  // keep the file under MAX_FILE: fix the riskiest faces first, as many as fit
  const room0 = MAX_FILE - u8.length + (Math.ceil(P.code.vs / 512) * 512 - P.code.vs) - 1024;
  let budget = Math.max(0, room0), list = [];
  for (const f of faces) { const s = per(f); if (s <= budget) { list.push(f); budget -= s; } }
  if (!list.length) return { bytes: u8, fixed: 0, skipped: faces.length };
  const need = list.reduce((s, f) => s + per(f), 0) + 256;
  const nxt = Math.min(...P.secs.filter(s => s.va > P.code.va).map(s => s.va)), room = nxt - P.code.va - P.code.vs;
  if (room < need) { u8 = growVas(u8, Math.ceil((need - room) / 0x1000) * 0x1000); P = secsOf(u8); }   // before touching CODE
  const code = P.code, c = u8.slice(code.ro, code.ro + code.vs), cdv = new DataView(c.buffer);
  const tail = findSig(c); if (tail < 0) throw new Error("no CODE signature");
  const th = findThunk(u8, P, c, tail);
  const blob = [], inner = [], outer = [], thf = [];
  const push = (...b) => { for (const x of b) blob.push(x); };
  const u16 = v => [v & 255, (v >> 8) & 255], u32 = v => [v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >>> 24) & 255];
  let skipped = faces.length - list.length, fixed = 0;
  for (const f of list) {
    const far = (tail + blob.length) - (f.o + 3) >= 32768;
    if (far && (th < 0 || f.end - f.o < 13)) { skipped++; continue; }
    const at = tail + blob.length, head = [...c.subarray(f.o + 1, f.idxAt - 1)];
    for (const t of f.tris) { push(0xFC, ...head, 3); for (const i of t) push(...(f.wide ? u16(f.idx[i]) : [f.idx[i]])); }
    const j = tail + blob.length, back = f.end - (j + 3);
    if (back >= -32768 && back < 32768) push(0x38, ...u16(back & 0xFFFF));
    else { const k = blob.length; inner.push(k + 3, k + 8); thf.push(["b", k + 8]); push(0xF0, 0x00, 0x68, ...u32(code.va + f.end), 0x68, 0, 0, 0, 0, 0xC3); }
    const go = at - (f.o + 3);
    if (go < 32768) { c[f.o] = 0x38; cdv.setInt16(f.o + 1, go, true); }
    else { c.set([0xF0, 0x00, 0x68, ...u32(code.va + at), 0x68, 0, 0, 0, 0, 0xC3], f.o); outer.push(f.o + 3, f.o + 8); thf.push(["c", f.o + 8]); }
    fixed++;
  }
  if (blob.length % 2) blob.push(0x1E);
  const B = Uint8Array.from(blob), bdv = new DataView(B.buffer);
  for (const [w, o] of thf) (w === "b" ? bdv : cdv).setUint32(o, code.va + th + B.length, true);
  const out = insertBlocks(u8, c, tail, B, inner, outer);
  return { bytes: out, fixed, skipped };
}

// check + fix until clean: after a fix the parser can walk on from the jump back and see faces it missed before
function fixAll(u8, parse, T = 2, passes = 4) {
  let bytes = u8, fixed = 0, left = [];
  for (let k = 0; k < passes; k++) {
    left = check(parse(bytes), T); if (!left.length) break;
    const r = fix(bytes, left); if (!r.fixed) break;
    bytes = r.bytes; fixed += r.fixed;
  }
  left = check(parse(bytes), T);
  return { bytes, fixed, left: left.length };
}

const API = { check, fix, fixAll, metric, triangulate, growVas, insertBlocks, MAX_FILE };
if (typeof module !== "undefined" && module.exports) module.exports = API; else root.SHCrashFix = API;
})(typeof self !== "undefined" ? self : this);
