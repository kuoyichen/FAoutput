// sh_x86.js: a small 32-bit x86 interpreter for the F0 escape blocks inside FA .SH files.
// FA.EXE runs those blocks as native code: they read control variables (import thunks in the SH), the aircraft object and a
// few FA globals, may patch bytes of the SH (C4 angles, vertex coordinates), and finally return to the bytecode with
// `push <VA> ; push <do_start_interp thunk> ; ret`. This interpreter covers the integer instruction set our generators and the
// stock shapes use (ModRM/SIB addressing, ALU, shifts, mul/div, movzx/movsx, setcc/cmovcc, push/pop/pushad/popad, call/ret).
// Anything else (FPU, string ops) stops the run with an error, and the caller falls back to static analysis.
(function (root) {
"use strict";

// mem: { r8(a), w8(a, v) } byte access; everything is little endian
function makeCpu(mem, opts = {}) {
  const R = new Int32Array(8);              // eax ecx edx ebx esp ebp esi edi
  let CF = 0, ZF = 0, SF = 0, OF = 0, DF = 0, eip = 0;
  const r8 = a => mem.r8(a >>> 0) & 255;
  const rd = (a, s) => s === 1 ? r8(a) : s === 2 ? r8(a) | r8(a + 1) << 8 : (r8(a) | r8(a + 1) << 8 | r8(a + 2) << 16 | r8(a + 3) << 24) >>> 0;
  const wr = (a, v, s) => { for (let k = 0; k < s; k++) mem.w8((a + k) >>> 0, v >>> (8 * k) & 255); };
  const mask = s => s === 4 ? 0xFFFFFFFF : s === 2 ? 0xFFFF : 0xFF;
  const sx = (v, s) => s === 4 ? v | 0 : s === 2 ? (v << 16) >> 16 : (v << 24) >> 24;
  const getR = (i, s) => s === 4 ? R[i] >>> 0 : s === 2 ? R[i] & 0xFFFF : i < 4 ? R[i] & 255 : R[i - 4] >>> 8 & 255;
  const setR = (i, v, s) => { if (s === 4) R[i] = v | 0; else if (s === 2) R[i] = (R[i] & ~0xFFFF) | (v & 0xFFFF); else if (i < 4) R[i] = (R[i] & ~255) | (v & 255); else R[i - 4] = (R[i - 4] & ~0xFF00) | ((v & 255) << 8); };
  const push = v => { R[4] -= 4; wr(R[4] >>> 0, v >>> 0, 4); };
  const pop = () => { const v = rd(R[4] >>> 0, 4); R[4] += 4; return v; };
  const fetch = n => { const v = rd(eip, n); eip = (eip + n) >>> 0; return v; };
  const szf = (v, s) => { v &= mask(s); ZF = v === 0 ? 1 : 0; SF = v >>> (8 * s - 1) & 1; };
  function alu(op, a, b, s) {   // returns result (op 7 = cmp: flags only)
    const m = mask(s), top = 8 * s - 1; let r;
    a = (a & m) >>> 0; b = (b & m) >>> 0;
    switch (op) {
      case 0: r = a + b; CF = r > m ? 1 : 0; r = (r & m) >>> 0; OF = ((~(a ^ b) & (a ^ r)) >>> top) & 1; break;
      case 2: { const c = CF; r = a + b + c; CF = r > m ? 1 : 0; r = (r & m) >>> 0; OF = ((~(a ^ b) & (a ^ r)) >>> top) & 1; break; }
      case 3: { const c = CF; r = a - b - c; CF = r < 0 ? 1 : 0; r = (r & m) >>> 0; OF = (((a ^ b) & (a ^ r)) >>> top) & 1; break; }
      case 5: case 7: r = a - b; CF = r < 0 ? 1 : 0; r = (r & m) >>> 0; OF = (((a ^ b) & (a ^ r)) >>> top) & 1; break;
      case 1: r = (a | b) >>> 0; CF = OF = 0; break;
      case 4: r = (a & b) >>> 0; CF = OF = 0; break;
      case 6: r = (a ^ b) >>> 0; CF = OF = 0; break;
    }
    szf(r, s); return r;
  }
  const cond = c => {
    switch (c >> 1) {
      case 0: return (OF === 1) !== !!(c & 1);
      case 1: return (CF === 1) !== !!(c & 1);
      case 2: return (ZF === 1) !== !!(c & 1);
      case 3: return (CF === 1 || ZF === 1) !== !!(c & 1);
      case 4: return (SF === 1) !== !!(c & 1);
      case 5: return !!(c & 1);   // parity: not tracked, treat PF as 0
      case 6: return (SF !== OF) !== !!(c & 1);
      case 7: return (ZF === 1 || SF !== OF) !== !!(c & 1);
    }
  };
  // ModRM: returns { reg, isReg, rm (reg index) | addr }
  function modrm() {
    const b = fetch(1), mod = b >> 6, reg = b >> 3 & 7, rm = b & 7;
    if (mod === 3) return { reg, isReg: true, rm };
    let a = 0;
    if (rm === 4) {
      const sib = fetch(1), ss = sib >> 6, ix = sib >> 3 & 7, bs = sib & 7;
      if (bs === 5 && mod === 0) a = fetch(4) | 0; else a = R[bs];
      if (ix !== 4) a += R[ix] << ss;
    } else if (rm === 5 && mod === 0) a = fetch(4) | 0;
    else a = R[rm];
    if (mod === 1) a += sx(fetch(1), 1); else if (mod === 2) a += fetch(4) | 0;
    return { reg, isReg: false, addr: a >>> 0 };
  }
  const ld = (M, s) => M.isReg ? getR(M.rm, s) : rd(M.addr, s);
  const st = (M, v, s) => { if (M.isReg) setR(M.rm, v, s); else wr(M.addr, v >>> 0, s); };
  function shift(kind, v, n, s) {
    const m = mask(s), bits = 8 * s; n &= 31; if (!n) return v & m;
    v = (v & m) >>> 0; let r;
    switch (kind) {
      case 0: n %= bits; r = ((v << n) | (v >>> (bits - n))) & m; CF = r & 1; break;
      case 1: n %= bits; r = ((v >>> n) | (v << (bits - n))) & m; CF = r >>> (bits - 1) & 1; break;
      case 4: case 6: r = n >= bits ? 0 : (v * Math.pow(2, n)) % (m + 1); CF = n <= bits ? (v >>> (bits - n)) & 1 : 0; break;
      case 5: r = n >= bits ? 0 : v >>> n; CF = (v >>> (n - 1)) & 1; break;
      case 7: { const sv = sx(v, s); r = (n >= bits ? (sv < 0 ? -1 : 0) : sv >> n) & m; CF = (sv >> Math.min(n - 1, 31)) & 1; break; }
      default: throw new Error("rcl/rcr");
    }
    r >>>= 0; szf(r, s); return r;
  }
  const flagsWord = () => CF | 2 | ZF << 6 | SF << 7 | DF << 10 | OF << 11;
  const setFlags = w => { CF = w & 1; ZF = w >> 6 & 1; SF = w >> 7 & 1; DF = w >> 10 & 1; OF = w >> 11 & 1; };

  // run from va until eip hits a stop address (stops: Set) ; returns { at, steps }
  function run(va, stops, maxSteps = 20000) {
    eip = va >>> 0;
    for (let n = 0; n < maxSteps; n++) {
      if (stops(eip)) return { at: eip, steps: n };
      if (opts.hook) { const h = opts.hook(eip, api); if (h) continue; }
      let s = 4, rep = 0; const at = eip;
      let op = fetch(1);
      for (;;) {
        if (op === 0x66) { s = 2; op = fetch(1); continue; }
        if (op === 0xF3 || op === 0xF2) { rep = op; op = fetch(1); continue; }
        if (op === 0x26 || op === 0x2E || op === 0x36 || op === 0x3E || op === 0x64 || op === 0x65) { op = fetch(1); continue; }
        break;
      }
      if (op < 0x40 && (op & 7) < 6) {     // ALU
        const k = op >> 3, form = op & 7;
        if (form < 4) { const bs = form & 1 ? s : 1, M = modrm(); const a = ld(M, bs), b = getR(M.reg, bs);
          if (form & 2) { const r = alu(k, b, a, bs); if (k !== 7) setR(M.reg, r, bs); } else { const r = alu(k, a, b, bs); if (k !== 7) st(M, r, bs); } }
        else { const bs = form === 4 ? 1 : s, imm = fetch(bs), r = alu(k, getR(0, bs), imm, bs); if (k !== 7) setR(0, r, bs); }
        continue;
      }
      if (op >= 0x40 && op <= 0x4F) { const i = op & 7, c = CF, v = getR(i, s), r = op < 0x48 ? alu(0, v, 1, s) : alu(5, v, 1, s); CF = c; setR(i, r, s); continue; }
      if (op >= 0x50 && op <= 0x57) { push(s === 2 ? getR(op & 7, 2) : R[op & 7]); continue; }
      if (op >= 0x58 && op <= 0x5F) { setR(op & 7, pop(), s); continue; }
      if (op === 0x60) { const sp = R[4]; for (let i = 0; i < 8; i++) push(i === 4 ? sp : R[i]); continue; }
      if (op === 0x61) { for (let i = 7; i >= 0; i--) { const v = pop(); if (i !== 4) R[i] = v; } continue; }
      if (op === 0x68) { push(fetch(4)); continue; }
      if (op === 0x6A) { push(sx(fetch(1), 1)); continue; }
      if (op === 0x69 || op === 0x6B) { const M = modrm(), a = sx(ld(M, s), s), b = op === 0x69 ? sx(fetch(s), s) : sx(fetch(1), 1); const r = Math.imul(a, b); setR(M.reg, r, s); CF = OF = (a * b !== sx(r, s)) ? 1 : 0; continue; }
      if (op >= 0x70 && op <= 0x7F) { const d = sx(fetch(1), 1); if (cond(op & 15)) eip = (eip + d) >>> 0; continue; }
      if (op === 0x80 || op === 0x81 || op === 0x83) { const bs = op === 0x80 ? 1 : s, M = modrm(), imm = op === 0x81 ? fetch(s) : sx(fetch(1), 1); const r = alu(M.reg, ld(M, bs), imm, bs); if (M.reg !== 7) st(M, r, bs); continue; }
      if (op === 0x84 || op === 0x85) { const bs = op === 0x84 ? 1 : s, M = modrm(); alu(4, ld(M, bs), getR(M.reg, bs), bs); continue; }
      if (op === 0x86 || op === 0x87) { const bs = op === 0x86 ? 1 : s, M = modrm(), a = ld(M, bs), b = getR(M.reg, bs); st(M, b, bs); setR(M.reg, a, bs); continue; }
      if (op >= 0x88 && op <= 0x8B) { const bs = op & 1 ? s : 1, M = modrm(); if (op & 2) setR(M.reg, ld(M, bs), bs); else st(M, getR(M.reg, bs), bs); continue; }
      if (op === 0x8D) { const M = modrm(); setR(M.reg, M.addr, s); continue; }
      if (op === 0x8F) { const M = modrm(); st(M, pop(), s); continue; }
      if (op === 0x90) continue;
      if (op >= 0x91 && op <= 0x97) { const a = getR(0, s), b = getR(op & 7, s); setR(0, b, s); setR(op & 7, a, s); continue; }
      if (op === 0x98) { if (s === 2) setR(0, sx(R[0], 1), 2); else R[0] = sx(R[0], 2); continue; }
      if (op === 0x99) { if (s === 2) setR(2, (R[0] << 16) >> 31, 2); else R[2] = R[0] >> 31; continue; }
      if (op === 0x9C) { push(flagsWord()); continue; }
      if (op === 0x9D) { setFlags(pop()); continue; }
      if (op >= 0xA0 && op <= 0xA3) { const bs = op & 1 ? s : 1, a = fetch(4); if (op & 2) wr(a, getR(0, bs), bs); else setR(0, rd(a, bs), bs); continue; }
      if (op === 0xA8 || op === 0xA9) { const bs = op === 0xA8 ? 1 : s; alu(4, getR(0, bs), fetch(bs), bs); continue; }
      if (op >= 0xB0 && op <= 0xB7) { setR(op & 7, fetch(1), 1); continue; }
      if (op >= 0xB8 && op <= 0xBF) { setR(op & 7, fetch(s), s); continue; }
      if (op === 0xC0 || op === 0xC1 || (op >= 0xD0 && op <= 0xD3)) { const bs = op & 1 ? s : 1, M = modrm(); const n = op <= 0xC1 ? fetch(1) : op <= 0xD1 ? 1 : R[1] & 255; st(M, shift(M.reg, ld(M, bs), n, bs), bs); continue; }
      if (op === 0xC2) { const n = fetch(2); eip = pop(); R[4] += n; continue; }
      if (op === 0xC3) { eip = pop(); continue; }
      if (op === 0xC6 || op === 0xC7) { const bs = op === 0xC6 ? 1 : s, M = modrm(); st(M, fetch(bs), bs); continue; }
      if (op === 0xE3) { const d = sx(fetch(1), 1); if (!(s === 2 ? R[1] & 0xFFFF : R[1])) eip = (eip + d) >>> 0; continue; }
      if (op >= 0xE0 && op <= 0xE2) { const d = sx(fetch(1), 1); R[1] = (R[1] - 1) | 0; if (R[1] && (op === 0xE2 || (op === 0xE1 ? ZF : !ZF))) eip = (eip + d) >>> 0; continue; }
      if (op === 0xE8) { const d = fetch(4) | 0; push(eip); eip = (eip + d) >>> 0; continue; }
      if (op === 0xE9) { const d = fetch(4) | 0; eip = (eip + d) >>> 0; continue; }
      if (op === 0xEB) { const d = sx(fetch(1), 1); eip = (eip + d) >>> 0; continue; }
      if (op === 0xF5) { CF ^= 1; continue; }
      if (op === 0xF8 || op === 0xF9) { CF = op & 1; continue; }
      if (op === 0xFC || op === 0xFD) { DF = op & 1; continue; }
      if (op === 0xF6 || op === 0xF7) {
        const bs = op === 0xF6 ? 1 : s, M = modrm(), v = ld(M, bs);
        switch (M.reg) {
          case 0: case 1: alu(4, v, fetch(bs), bs); break;
          case 2: st(M, ~v, bs); break;
          case 3: { const r = alu(5, 0, v, bs); CF = v & mask(bs) ? 1 : 0; st(M, r, bs); break; }
          case 4: case 5: {
            const a = getR(0, bs);
            if (bs === 1) { const r = M.reg === 4 ? a * v : sx(a, 1) * sx(v, 1); setR(0, r & 0xFFFF, 2); }
            else if (bs === 2) { const r = M.reg === 4 ? a * v : sx(a, 2) * sx(v, 2); setR(0, r & 0xFFFF, 2); setR(2, (r >> 16) & 0xFFFF, 2); }
            else { const big = M.reg === 4 ? BigInt(a >>> 0) * BigInt(v >>> 0) : BigInt(a | 0) * BigInt(v | 0); R[0] = Number(BigInt.asIntN(32, big)); R[2] = Number(BigInt.asIntN(32, big >> 32n)); }
            break;
          }
          case 6: case 7: {
            if (!(v & mask(bs))) throw new Error("divide by zero");
            if (bs === 4) {
              const num = (BigInt(R[2] >>> 0) << 32n) | BigInt(R[0] >>> 0), sn = M.reg === 7 ? BigInt.asIntN(64, num) : num, dvs = M.reg === 7 ? BigInt(v | 0) : BigInt(v >>> 0);
              R[0] = Number(BigInt.asIntN(32, sn / dvs)); R[2] = Number(BigInt.asIntN(32, sn % dvs));
            } else if (bs === 2) {
              const num = ((R[2] & 0xFFFF) << 16 | (R[0] & 0xFFFF)), n2 = M.reg === 7 ? num | 0 : num >>> 0, d = M.reg === 7 ? sx(v, 2) : v;
              setR(0, Math.trunc(n2 / d), 2); setR(2, n2 % d, 2);
            } else {
              const num = R[0] & 0xFFFF, n2 = M.reg === 7 ? sx(num, 2) : num, d = M.reg === 7 ? sx(v, 1) : v;
              setR(0, Math.trunc(n2 / d) & 255, 1); setR(4, (n2 % d) & 255, 1);
            }
            break;
          }
        }
        continue;
      }
      if (op === 0xFE || op === 0xFF) {
        const bs = op === 0xFE ? 1 : s, M = modrm();
        if (M.reg === 0 || M.reg === 1) { const c = CF, r = alu(M.reg ? 5 : 0, ld(M, bs), 1, bs); CF = c; st(M, r, bs); continue; }
        if (op === 0xFF && M.reg === 2) { const t = ld(M, 4); push(eip); eip = t; continue; }
        if (op === 0xFF && M.reg === 4) { eip = ld(M, 4); continue; }
        if (op === 0xFF && M.reg === 6) { push(ld(M, s)); continue; }
        throw new Error("op FF/" + M.reg + " at " + at.toString(16));
      }
      if (op === 0x0F) {
        const o2 = fetch(1);
        if (o2 >= 0x80 && o2 <= 0x8F) { const d = fetch(4) | 0; if (cond(o2 & 15)) eip = (eip + d) >>> 0; continue; }
        if (o2 >= 0x90 && o2 <= 0x9F) { const M = modrm(); st(M, cond(o2 & 15) ? 1 : 0, 1); continue; }
        if (o2 >= 0x40 && o2 <= 0x4F) { const M = modrm(), v = ld(M, s); if (cond(o2 & 15)) setR(M.reg, v, s); continue; }
        if (o2 === 0xA4 || o2 === 0xA5 || o2 === 0xAC || o2 === 0xAD) {   // shld / shrd
          const M = modrm(), n = (o2 & 1 ? R[1] : fetch(1)) & 31, bits = 8 * s; if (!n) continue;
          const d = BigInt(ld(M, s) >>> 0), r = BigInt(getR(M.reg, s) >>> 0), B = BigInt(bits), N = BigInt(n), m = (1n << B) - 1n;
          const v = o2 < 0xAC ? ((d << N) | (r >> (B - N))) & m : ((d >> N) | (r << (B - N))) & m;
          CF = Number(o2 < 0xAC ? (d >> (B - N)) & 1n : (d >> (N - 1n)) & 1n); st(M, Number(v), s); szf(Number(v), s); continue;
        }
        if (o2 === 0xAF) { const M = modrm(), a = sx(getR(M.reg, s), s), b = sx(ld(M, s), s), r = Math.imul(a, b); setR(M.reg, r, s); CF = OF = (a * b !== sx(r, s)) ? 1 : 0; continue; }
        if (o2 === 0xB6 || o2 === 0xB7) { const M = modrm(); setR(M.reg, ld(M, o2 === 0xB6 ? 1 : 2), s); continue; }
        if (o2 === 0xBE || o2 === 0xBF) { const M = modrm(), bs = o2 === 0xBE ? 1 : 2; setR(M.reg, sx(ld(M, bs), bs), s); continue; }
        throw new Error("op 0F " + o2.toString(16) + " at " + at.toString(16));
      }
      throw new Error("op " + op.toString(16) + " at " + at.toString(16) + (rep ? " (rep)" : ""));
    }
    throw new Error("x86 step limit");
  }
  const api = { R, run, push, pop, rd, wr, get eip() { return eip; }, set eip(v) { eip = v >>> 0; } };
  return api;
}

const API = { makeCpu };
if (typeof module !== "undefined" && module.exports) module.exports = API; else root.SHX86 = API;
})(typeof self !== "undefined" ? self : this);
