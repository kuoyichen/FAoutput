// sh_flow.js: run an FA .SH shape the way FA.EXE does and record what it draws.
// The bytecode is executed from CODE+0x0E like FA's threaded interpreter: 82 vertex loads fill one global vertex table
// (transformed by the C4 part frames active at that moment), FC faces read it, both subtrees of every BSP plane node run
// (only their order depends on the eye), 12 calls, 38/48 jumps, 40 animation switches (one frame), C4 parts, C8/A6 LOD
// switches (the nearest LOD). F0 escapes are native x86: they run in SHX86 (sh_x86.js) against a copy of the file mapped
// at its PE addresses, a fake aircraft object and the FA globals the stock and generated blocks read, and come back to the
// bytecode through do_start_interp, exactly as in the game. So every generator trick (face jumps, trampolines, stores,
// moving surfaces, folding wings, stopping props, growing flames) is followed without pattern matching.
// The result is the ground truth the editors' parser (SHCore) is checked against (tools/test_sh_flow.cjs), and
// SHCore.parseModel uses it to repair faces its own pass resolved wrongly or missed.
(function (root) {
"use strict";
const X86 = typeof module !== "undefined" && module.exports ? require("./sh_x86.js") : root.SHX86;
const SIG = [1, 2, 3, 2, 1, 2, 3, 2, 1];

function pe(u8) {
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  if (u8[0] !== 0x4D || u8[1] !== 0x5A) return null;
  const p = dv.getUint32(0x3C, true), ns = dv.getUint16(p + 6, true), opt = dv.getUint16(p + 20, true), secs = [];
  for (let i = 0; i < ns; i++) {
    const s = p + 24 + opt + i * 40;
    secs.push({ name: String.fromCharCode(...u8.subarray(s, s + 8)).replace(/\0.*$/, ""), vs: dv.getUint32(s + 8, true), va: dv.getUint32(s + 12, true), rs: dv.getUint32(s + 16, true), ro: dv.getUint32(s + 20, true) });
  }
  return { p, opt, secs, imp: dv.getUint32(p + 24 + 104, true) };
}
// import name -> thunk VA (`FF 25 [IAT]` in CODE after the signature)
function imports(u8, P, code, cbase) {
  const out = {}, dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  try {
    const r2o = r => { for (const s of P.secs) if (r >= s.va && r < s.va + Math.max(s.vs, s.rs)) return r - s.va + s.ro; return -1; };
    const str = o => { let s = ""; while (o >= 0 && o < u8.length && u8[o]) s += String.fromCharCode(u8[o++]); return s; };
    const thunkAt = new Map(); for (let o = 0; o + 6 <= code.length; o++) if (code[o] === 0xFF && code[o + 1] === 0x25) thunkAt.set(code[o + 2] | code[o + 3] << 8 | code[o + 4] << 16 | code[o + 5] << 24, o);
    for (let d = r2o(P.imp); d >= 0 && dv.getUint32(d + 12, true); d += 20) {
      const iat = dv.getUint32(d + 16, true); let t = r2o(dv.getUint32(d, true) || iat);
      for (let k = 0; t >= 0 && dv.getUint32(t, true); k++, t += 4) {
        const name = str(r2o(dv.getUint32(t, true)) + 2), o = thunkAt.get(iat + 4 * k);
        if (o != null) out[name] = cbase + o;
      }
    }
  } catch (e) {}
  return out;
}

// ---- transforms in SH vertex space (x right, y fwd, z up), same conventions as SHCore ----
const I3 = () => ({ m: [1, 0, 0, 0, 1, 0, 0, 0, 1], t: [0, 0, 0] });
const apply = (T, v) => [T.m[0] * v[0] + T.m[1] * v[1] + T.m[2] * v[2] + T.t[0], T.m[3] * v[0] + T.m[4] * v[1] + T.m[5] * v[2] + T.t[1], T.m[6] * v[0] + T.m[7] * v[1] + T.m[8] * v[2] + T.t[2]];
function compose(A, B) { const m = [], a = A.m, b = B.m; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) m.push(a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j]); return { m, t: apply(A, B.t) }; }
function rotateDeg(v, hdg, pitch, roll) {
  let [x, y, z] = v; const r = roll * Math.PI / 180, p = -pitch * Math.PI / 180, h = hdg * Math.PI / 180;
  [x, y] = [x * Math.cos(r) - y * Math.sin(r), x * Math.sin(r) + y * Math.cos(r)];
  [y, z] = [y * Math.cos(p) - z * Math.sin(p), y * Math.sin(p) + z * Math.cos(p)];
  return [x * Math.cos(h) + z * Math.sin(h), y, -x * Math.sin(h) + z * Math.cos(h)];
}
function c4Tf(pos, rot) {   // SH v (x, fwd, up) -> SH (x, fwd, up) of a C4 part
  const deg = rot.map(a => a * 360 / 65536);
  const g = v => { const r = rotateDeg([v[0], v[2], v[1]], deg[0], deg[1], deg[2]); return [pos[0] + r[0], pos[2] + r[2], pos[1] + r[1]]; };
  const o = g([0, 0, 0]), ex = g([1, 0, 0]), ey = g([0, 1, 0]), ez = g([0, 0, 1]);
  return { m: [ex[0] - o[0], ey[0] - o[0], ez[0] - o[0], ex[1] - o[1], ey[1] - o[1], ez[1] - o[1], ex[2] - o[2], ey[2] - o[2], ez[2] - o[2]], t: o };
}

// FA globals used by F0 blocks (FA.EXE, base 0x400000)
const G = { EYE: 0x51cdaa, HANDLE: 0x51ce26, IDX: 0x580bec, NOBJ: 0x553838, OBJS: 0x553848, PLAYER: 0x520a1c, VROLL: 0x5451e8, VPITCH: 0x5451ec, CLOCK: 0x552928, TGT: 0x593758 };
const OBJ = 0x600000, IDX = 5, PLAYER_OTHER = 9, TIMEFN = 0x5F0000, STACK = 0x7FF000;

// opts: { vars: {importName: value}, mem: {VA: [value, bytes]}, frame, eye: [x, up, fwd], obj: false | {speed, thrust, alt, agl, g, bank, hp, player, stations: [[typeName, count]...]},
//         clock, lod: 0 (nearest), maxOps }
function run(u8in, opts = {}) {
  const u8 = u8in instanceof Uint8Array ? u8in : new Uint8Array(u8in);
  const P = pe(u8); if (!P) throw new Error("not a PE SH");
  const code = P.secs.find(s => s.name === "CODE") || P.secs[0];
  const top = Math.max(...P.secs.map(s => s.va + Math.max(s.vs, s.rs)));
  const img = new Uint8Array(top + 16);
  for (const s of P.secs) img.set(u8.subarray(s.ro, s.ro + Math.min(s.rs, u8.length - s.ro)), s.va);
  const CB = code.va, cEnd = code.va + Math.min(code.vs, code.rs);
  const sparse = new Map(); let stationRead = false;
  const ST0 = OBJ + 0x400, ST1 = OBJ + 0x400 + 0x11 * 24;
  const mem = { r8: a => { if ((a >= ST0 && a < ST1) || (a >= OBJ + 0x114 && a < OBJ + 0x118)) stationRead = true; return a < img.length ? img[a] : (sparse.get(a) || 0); }, w8: (a, v) => { if (a < img.length) img[a] = v; else sparse.set(a, v); } };
  const w = (a, v, s) => { for (let k = 0; k < s; k++) mem.w8(a + k, (v >>> (8 * k)) & 255); };
  const imp = imports(u8, P, img.subarray(CB, cEnd), CB);
  const startInterp = imp.do_start_interp;
  const thunkSet = new Set(Object.values(imp));

  // control variables live in the thunks (FA's loader points them at the real variables)
  // every variable starts at 0 (the thunk bytes `FF 25 ..` are not values). Thunks are found by bytes too: some shapes
  // (WASP container, KC-135 builds) have an import table this reader does not follow
  let sigAt = cEnd; for (let a = cEnd - 9; a >= CB; a--) { let k = 0; while (k < 9 && img[a + k] === SIG[k]) k++; if (k === 9) { sigAt = a; break; } }
  const thunks = new Set(); for (let a = sigAt + 9; a + 6 <= cEnd; a++) if (img[a] === 0xFF && img[a + 1] === 0x25) { thunks.add(a); a += 5; }
  for (const a of thunks) { if (a === imp.do_start_interp) continue; let named = null; for (const [k, v] of Object.entries(imp)) if (v === a) named = k; if (named && named[0] === "@") continue; w(a, 0, 6); }
  const vars = Object.assign({ _PLgearDown: 1, _PLgearPos: 0 }, opts.vars || {});
  for (const [k, v] of Object.entries(vars)) if (imp[k] != null) w(imp[k], v, 2);
  // the object being drawn
  const o = opts.obj === false ? null : Object.assign({ speed: 0, thrust: 0, alt: 17, agl: 0, g: 256, bank: 0, hp: 100, player: false, stations: null }, opts.obj || {});
  w(G.HANDLE, o ? (0x30000 | IDX) : 0, 4); w(G.IDX, IDX, 2); w(G.NOBJ, 50, 2); w(G.OBJS + IDX * 4, o ? OBJ : 0, 4);
  w(G.PLAYER, o && o.player ? IDX : PLAYER_OTHER, 2); w(G.CLOCK, opts.clock || 1000, 4); w(G.TGT, TIMEFN, 4);
  if (o) {
    w(OBJ, 4, 1); w(OBJ + 0x0E, o.hp, 2); w(OBJ + 0x15, o.alt << 8, 4); w(OBJ + 0x2F, (o.alt - o.agl) << 8, 4);
    w(OBJ + 0x34, o.speed << 8, 4); w(OBJ + 0x1EE, o.thrust << 8, 4); w(OBJ + 0x19B, o.g, 4); w(OBJ + 0x21, o.bank, 2); w(OBJ + 0x114, 0x400, 4);
    if (o.stations) {
      let ta = 0x610000;
      o.stations.forEach((s, i) => {
        if (!s) return; const [nm, n] = s, a = ta; ta += 0x80;
        w(a, /^(TANK|GAS|FUEL)/i.test(nm) ? 8 : 7, 1); w(a + 5, a + 0x40, 4); for (let k = 0; k < nm.length; k++) w(a + 0x40 + k, nm.charCodeAt(k), 1);
        w(OBJ + 0x400 + i * 0x11, a, 4); w(OBJ + 0x404 + i * 0x11, n, 2);
      });
    }
  }
  const eye = opts.eye || [4000, 2500, 6000];   // x, up, fwd (model units): above, right, in front
  eye.forEach((v, k) => w(G.EYE + 2 * k, Math.max(-32768, Math.min(32767, Math.round(v))), 2));
  for (const [a, vs] of Object.entries(opts.mem || {})) w(+a, vs[0], vs[1]);   // opts.mem: {VA: [value, bytes]} (e.g. stick 0x5451EC)

  // FA functions imported by stock shapes (fastcall, `@Name@argbytes`): answer with a plain value and return to the caller
  const fnAt = new Map(); for (const [k, v] of Object.entries(imp)) if (k[0] === "@") fnAt.set(v, k);
  const FN = Object.assign({ "@HARDNumLoaded@8": () => 1, "@HardpointAngle@4": () => 0 }, opts.fn || {});
  const cpu = X86.makeCpu(mem, { hook: (eip, api) => {
    if (eip === TIMEFN) { api.R[0] = ((opts.clock || 1000) * 4) | 0; api.eip = api.pop(); return true; }
    const nm = fnAt.get(eip);
    if (nm) { if (/HARD/i.test(nm)) stationRead = true; const f = FN[nm], m = /@(\d+)$/.exec(nm), extra = m ? Math.max(0, +m[1] / 4 - 2) : 0; api.R[0] = f ? f(api.R[1], api.R[2]) | 0 : 0; api.eip = api.pop(); api.R[4] += 4 * extra; return true; }
    return false;
  } });

  const b = a => img[a], h = a => (img[a] | img[a + 1] << 8) << 16 >> 16, H = a => img[a] | img[a + 1] << 8;
  const R = { faces: [], bufs: [], f6: [], insts: [{ T: I3(), parent: -1, at: -1 }], x86: [], unknown: [], lodSwitch: [], anim: [], u8, CB, imp };
  const slots = [];   // global vertex table: { p: [x,fwd,up] world, src: [bufIndex, k] }
  let ops = 0; const maxOps = opts.maxOps || 3e6;
  const inCode = a => a >= CB && a < cEnd;

  function x86(at, inst) {   // F0 00 at `at`: run the native block, return the bytecode VA it hands back to
    const rec = { at: at - CB, ok: false };
    R.x86.push(rec);
    cpu.R.fill(0); cpu.R[4] = STACK; stationRead = false;
    // FA's own blocks and ours hand back with `push <VA> ; push <thunk> ; ret`; the thunk is do_start_interp (shapes without an
    // import table still have the `FF 25` thunk), so any jump onto a thunk counts as the return to the interpreter
    const isThunk = e => startInterp != null ? e === startInterp : thunks.has(e);
    try {
      const r = cpu.run(at + 2, e => isThunk(e) || (!fnAt.has(e) && e !== TIMEFN && !(e > 0x1000 && e < 0x600000)), 2000000);
      if (!isThunk(r.at)) { rec.err = "left to " + r.at.toString(16); return -1; }
      const back = cpu.pop(); rec.ok = true; rec.back = back - CB; rec.loadout = stationRead; return back;
    } catch (e) { rec.err = e.message; return -1; }
  }

  // tag: "store" once the path went through an F0 block that reads the aircraft's stations (or one listed in opts.loadout)
  const loadoutAt = opts.loadout || new Set();
  const CS=[];function exec(p, inst, depth, tag) { const cs0=CS.length; try { return exec_(p, inst, depth, tag); } finally { CS.length=cs0; } }
  function exec_(p, inst, depth, tag) {
    if (depth > 200) { R.unknown.push({ at: p - CB, why: "depth" }); return; }
    const T = R.insts[inst].T;
    for (;;) {
      if (++ops > maxOps) throw new Error("op limit");
      if (!inCode(p)) { R.unknown.push({ at: p - CB, why: "out of code" }); return; }
      const op = b(p);
      if (op === 0x1E) return;
      if (op === 0xBC) { p += 2; continue; }
      if (op === 0x38) { p = p + 3 + h(p + 1); continue; }
      if (op !== 0xFC && op !== 0xF6 && b(p + 1) !== 0) { R.unknown.push({ at: p - CB, op }); return; }
      switch (op) {
        case 0x00: return;
        case 0x82: {
          const n = H(p + 2), t = H(p + 4) >> 3, bi = R.bufs.length;
          R.bufs.push({ o: p - CB, n, slot: t, inst });
          for (let k = 0; k < n; k++) { const q = p + 6 + 6 * k; slots[t + k] = { p: apply(T, [h(q), h(q + 2), h(q + 4)]), src: [bi, k] }; }
          p += 6 + 6 * n; continue;
        }
        case 0xFC: {
          const fl = H(p + 1), col = b(p + 3); let q = p + 5, nrm = null;
          if (fl & 0x60) { nrm = [h(q), h(q + 2), h(q + 4)]; q += 6 + (fl & 0x200 ? 3 : 6); }
          const k = b(q); q += 1; const idx = [];
          for (let j = 0; j < k; j++) { idx.push(fl & 0x400 ? H(q) : b(q)); q += fl & 0x400 ? 2 : 1; }
          let uv = null;
          if (fl & 4) { uv = []; for (let j = 0; j < k; j++) { if (fl & 0x100) { uv.push([b(q), b(q + 1)]); q += 2; } else { uv.push([H(q), H(q + 2)]); q += 4; } } }
          const S = idx.map(i => slots[i]);
          const k0 = (p - CB) + pathOf(inst), nk = (keyN.get(k0) || 0) + 1; keyN.set(k0, nk);
          R.faces.push({ o: p - CB, key: k0 + "#" + nk, end: q - CB, fl, col, nrm, idx, uv, inst, pts: S.map(s => s ? s.p : null), src: S.map(s => s ? s.src : null), seq: R.faces.length, tag, cs: CS.slice() });
          p = q; continue;
        }
        case 0xF6: { const s = H(p + 1); R.f6.push({ o: p - CB, slot: s, src: slots[s] ? slots[s].src : null }); p += 7; continue; }
        case 0x06: case 0x0C: case 0x0E: case 0x10: case 0x6C: {
          const L = op === 0x06 ? 18 : op === 0x6C ? 10 : 14, A = p + L - 2 + h(p + L - 4), B = p + L + h(p + L - 2);
          const lt = applyInv(T, eye);
          let v;
          if (op === 0x06) v = h(p + 2) * (lt[0] + h(p + 4)) + h(p + 6) * (lt[1] + h(p + 8)) + h(p + 10) * (lt[2] + h(p + 12));
          else if (op === 0x6C) { const vr = H(p + 2); v = ({ 6: lt[0], 8: lt[1], 10: lt[2] }[vr] ?? 0) - h(p + 4); }
          else { const ax = { 0x0C: [1, 2], 0x0E: [0, 2], 0x10: [0, 1] }[op]; v = h(p + 2) * (lt[ax[0]] + h(p + 4)) + h(p + 6) * (lt[ax[1]] + h(p + 8)); }
          for (const t of v >= 0 ? [A, B] : [B, A]) { CS.push('N'+(p-CB).toString(16)+(t===A?'a':'b')); exec(t, inst, depth + 1, tag); CS.pop(); }
          p += L; continue;
        }
        case 0x12: CS.push('C'+(p-CB).toString(16)); exec(p + 4 + h(p + 2), inst, depth + 1, tag); CS.pop(); p += 4; continue;
        case 0x48: p = p + 4 + h(p + 2); continue;
        case 0x40: { const n = H(p + 2); if (!n || n > 64) { R.unknown.push({ at: p - CB, op }); return; }
          const f = (opts.frame || 0) % n; R.anim.push({ at: p - CB, n, f }); p = p + 4 + 2 * f + h(p + 4 + 2 * f); continue; }
        case 0xC4: {
          const pos = [h(p + 2), h(p + 4), h(p + 6)], rot = [h(p + 8), h(p + 10), h(p + 12)];
          R.insts.push({ T: compose(T, c4Tf(pos, rot)), parent: inst, at: p - CB, pos, rot });
          CS.push('P'+(p-CB).toString(16)); exec(p + 16 + h(p + 14), R.insts.length - 1, depth + 1, tag); CS.pop(); p += 16; continue;
        }
        case 0xC8: R.lodSwitch.push({ at: p - CB, dist: h(p + 2), to: p + 8 + h(p + 6) - CB }); p += 8; continue;
        case 0xA6: R.lodSwitch.push({ at: p - CB, a6: true, to: p + 6 + h(p + 2) - CB }); p += 6; continue;
        case 0x96: p += 6; continue;
        case 0x72: case 0xAC: case 0xB8: case 0xCA: case 0xDA: p += 4; continue;   // stock shapes (lines, shadows, effects): skipped
        case 0xB2: case 0x70: p += 2; continue;
        case 0x66: p += 10; continue;
        case 0xD0: case 0xE0: p += 4; continue;
        case 0x7A: p += 10; continue;
        case 0x78: p += 12; continue;
        case 0x42: { let q = p + 2; while (img[q] && q < cEnd) q++; p = q + 1; continue; }
        case 0xE2: p += 16; continue;
        case 0xCE: p += 0x28; continue;
        case 0xF2: p += 4; continue;
        case 0xF0: { const back = x86(p, inst), rec = R.x86[R.x86.length - 1]; if (back < 0 || !inCode(back)) return; CS.push('F'+(p-CB).toString(16)+'>'+(back-CB).toString(16));
          if (rec.loadout || loadoutAt.has(p - CB)) tag = "store"; p = back; continue; }
        default: R.unknown.push({ at: p - CB, op }); return;
      }
    }
  }
  // identity of a part placement across runs: the chain of C4 records that placed it
  const keyN = new Map();   // the same record drawn twice under one placement (shared code called with other vertices)
  function pathOf(i) { const I = R.insts[i]; if (I.path == null) I.path = i ? pathOf(I.parent) + "/" + I.at : ""; return I.path; }
  function applyInv(T, e) {   // eye (x, up, fwd) into the frame of T, returned as (x, up, fwd)
    const v = [e[0] - T.t[0], e[2] - T.t[1], e[1] - T.t[2]], m = T.m;
    // T.m is a rotation (orthonormal) for C4 parts: inverse = transpose
    const r = [m[0] * v[0] + m[3] * v[1] + m[6] * v[2], m[1] * v[0] + m[4] * v[1] + m[7] * v[2], m[2] * v[0] + m[5] * v[1] + m[8] * v[2]];
    return [r[0], r[2], r[1]];
  }
  try { exec(CB + 0x0E, 0, 0, null); } catch (e) { R.error = e.message; }
  R.code = img.subarray(CB, cEnd);
  return R;
}

// Every FC record any state could draw: all branches, all animation frames, all LODs, and for each F0 block every
// bytecode address it can hand back to (`push X ; push <thunk> ; ret`, `mov [esp], X`, store-list tables), found by a byte
// scan. Over-approximates on purpose: a face outside this set is dead bytes (skipped or replaced by a generator).
function reach(u8in) {
  const u8 = u8in instanceof Uint8Array ? u8in : new Uint8Array(u8in);
  const P = pe(u8); if (!P) return null;
  const code = P.secs.find(s => s.name === "CODE") || P.secs[0];
  const c = u8.subarray(code.ro, code.ro + Math.min(code.vs, code.rs)), L = c.length, CB = code.va;
  const h = a => (c[a] | c[a + 1] << 8) << 16 >> 16, H = a => c[a] | c[a + 1] << 8, D = a => (c[a] | c[a + 1] << 8 | c[a + 2] << 16 | c[a + 3] << 24) >>> 0;
  let sig = L; for (let o = L - 9; o >= 0; o--) { let k = 0; while (k < 9 && c[o + k] === SIG[k]) k++; if (k === 9) { sig = o; break; } }
  const isThunk = o => o >= sig && o + 6 <= L && c[o] === 0xFF && c[o + 1] === 0x25;
  const faces = new Set(), seen = new Set(), stack = [0x0E], x86seen = new Set();
  const ok = t => t >= 0 && t < sig;
  function scanX86(s, depth) {
    if (x86seen.has(s) || depth > 3) return; x86seen.add(s);
    for (let k = s; k < Math.min(s + 0x400, L - 5); k++) {
      if (c[k] === 0x68) { const X = D(k + 1) - CB; if (ok(X) && !isThunk(X)) stack.push(X); }
      else if (c[k] === 0xC7 && c[k + 1] === 0x04 && c[k + 2] === 0x24) { const X = D(k + 3) - CB; if (ok(X)) stack.push(X); }
      else if (c[k] === 0xE8 || c[k] === 0xE9) { const X = k + 5 + (D(k + 1) | 0); if (X > 0 && X < L && !isThunk(X)) scanX86(X, depth + 1); }
      if (c[k] === 0x68 && c[k + 5] === 0x68 && isThunk(D(k + 6) - CB) && c[k + 10] === 0xC3 && k > s + 0x300) break;
    }
  }
  while (stack.length) {
    let p = stack.pop();
    for (let g = 0; g < 200000; g++) {
      if (!ok(p) || seen.has(p)) break; seen.add(p);
      const op = c[p];
      if (op === 0x1E) break;
      if (op === 0xBC) { p += 2; continue; }
      if (op === 0x38) { p = p + 3 + h(p + 1); continue; }
      if (op !== 0xFC && op !== 0xF6 && c[p + 1] !== 0) break;
      if (op === 0) break;
      if (op === 0x82) { p += 6 + 6 * H(p + 2); continue; }
      if (op === 0xFC) {
        const fl = H(p + 1); let q = p + 5; if (fl & 0x60) q += 6 + (fl & 0x200 ? 3 : 6);
        const k = c[q]; q += 1 + (fl & 0x400 ? 2 * k : k); if (fl & 4) q += k * (fl & 0x100 ? 2 : 4);
        faces.add(p); p = q; continue;
      }
      if (op === 0xF6) { p += 7; continue; }
      if (op === 0x06 || op === 0x0C || op === 0x0E || op === 0x10 || op === 0x6C) { const Lr = op === 0x06 ? 18 : op === 0x6C ? 10 : 14; stack.push(p + Lr - 2 + h(p + Lr - 4), p + Lr + h(p + Lr - 2)); p += Lr; continue; }
      if (op === 0x12) { stack.push(p + 4 + h(p + 2)); p += 4; continue; }
      if (op === 0x48) { p = p + 4 + h(p + 2); continue; }
      if (op === 0x40) { const n = H(p + 2); if (n > 64) break; for (let j = 0; j < n; j++) stack.push(p + 4 + 2 * j + h(p + 4 + 2 * j)); break; }
      if (op === 0xC4) { stack.push(p + 16 + h(p + 14)); p += 16; continue; }
      if (op === 0xC8) { stack.push(p + 8 + h(p + 6)); p += 8; continue; }
      if (op === 0xA6) { stack.push(p + 6 + h(p + 2)); p += 6; continue; }
      const skip = { 0x96: 6, 0x72: 4, 0xAC: 4, 0xB8: 4, 0xCA: 4, 0xDA: 4, 0xB2: 2, 0x70: 2, 0x66: 10, 0xD0: 4, 0xE0: 4, 0x7A: 10, 0x78: 12, 0xE2: 16, 0xCE: 0x28, 0xF2: 4 }[op];
      if (skip) { p += skip; continue; }
      if (op === 0x42) { let q = p + 2; while (c[q] && q < L) q++; p = q + 1; continue; }
      if (op === 0xF0) {
        // loadout stub `F0 00 68 imm32 E8 rel32` + rel16 list table: every list
        if (c[p + 2] === 0x68 && c[p + 7] === 0xE8) { const tb = p + 12, n1 = h(tb + 2); if (n1 > 0 && n1 <= 64) for (let k = 0; k < n1 / 2; k++) stack.push(tb + h(tb + 2 * k)); scanX86(p + 12 + (D(p + 8) | 0), 1); break; }
        scanX86(p + 2, 0); break;
      }
      break;
    }
  }
  return faces;
}

// What the pages show: FA's own view of the shape without an aircraft object (menu screens: default loadout, wings spread,
// parked props), with the faces of loadout stores tagged "store". Store faces are the records an aircraft draws only when its
// stations are loaded: runs with every station holding one weapon type (a few types, so every kind list is reached) against a
// run with empty stations, all else equal.
const STORE_NAMES = [["AIM-9M", 7], ["AIM-120", 7], ["AIM-7M", 7], ["AIM-54C", 7], ["MK-82", 7], ["MK-84", 7], ["GBU-12", 7], ["AGM-88", 7], ["AGM-65", 7], ["LAU-10", 7], ["CBU-87", 7], ["TANK", 8],
  ["R-73", 7], ["R-27R", 7], ["R-77", 7], ["AA-11", 7], ["AA-10", 7], ["FAB-500", 7], ["KAB-500", 7], ["Kh-31P", 7], ["Kh-58", 7], ["Kh-29", 7], ["S-8K", 7], ["S-5M", 7], ["B-8M", 7], ["MK-83", 7]];
function view(u8, opts = {}) {
  const base = Object.assign({}, opts, { obj: { stations: [] } });
  const E = run(u8, base), empty = new Set(E.faces.map(f => f.o)), store = new Set();
  let clean = !E.error && E.x86.every(x => x.ok);
  if (E.x86.length) for (const [nm] of STORE_NAMES) {
    const R = run(u8, Object.assign({}, opts, { obj: { stations: Array.from({ length: 16 }, () => [nm, 4]) } }));
    for (const f of R.faces) if (!empty.has(f.o)) store.add(f.o);
  }
  const V = run(u8, Object.assign({}, opts, { obj: false }));
  for (const f of V.faces) if (store.has(f.o)) f.tag = "store";
  V.clean = clean && !V.error && !V.unknown.length && V.x86.every(x => x.ok);
  V.storeOffsets = store;
  return V;
}

const API = { run, view, reach, pe, imports, c4Tf, compose, apply, I3 };
if (typeof module !== "undefined" && module.exports) module.exports = API; else root.SHFlow = API;
})(typeof self !== "undefined" ? self : this);
