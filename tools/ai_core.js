// ai_core.js: Fighters Anthology AI compiler (.AI script -> .BI module) and .BI disassembler.
// JavaScript port of tools/aic.py; both build all 9 stock BI files byte-for-byte (only the PE
// timestamp differs). Format and language: skill/FA_AI_BI.MD. Used by tools/ai_editor.html; also
// runs under Node for tests (load with vm and a `self` object; the repo's package.json is type=module).
(function (root) {
  "use strict";
  const OP = { push32: 0x01, push16: 0x02, push8: 0x03, pop: 0x04, store: 0x05, load: 0x06, str: 0x07,
    mul: 0x08, div: 0x09, mod: 0x0a, add: 0x0b, sub: 0x0c, gt: 0x12, ge: 0x13, le: 0x14, lt: 0x15, eq: 0x16, ne: 0x17,
    land: 0x18, lor: 0x19, abs: 0x1a, neg: 0x1b, lnot: 0x1c, random: 0x1d, percent: 0x1e, chance: 0x1f,
    jmp: 0x20, jz: 0x23, switch: 0x24, end: 0x25, call: 0x26, line: 0x28 };
  const OPNAME = {}; for (const k in OP) OPNAME[OP[k]] = k;
  const SIG = [1, 2, 3, 2, 1, 2, 3, 2, 1];
  const ANY = 0x7fffffff;
  const UNARY = { not: "lnot", neg: "neg", abs: "abs", random: "random", percent: "percent", chance: "chance" };
  const LEVELS = [["||"], ["&&"], ["==", "!=", "<", ">", "<=", ">="], ["+", "-"], ["*", "/", "%"]];
  const BINOP = { "||": "lor", "&&": "land", "==": "eq", "!=": "ne", "<": "lt", ">": "gt", "<=": "le", ">=": "ge",
    "+": "add", "-": "sub", "*": "mul", "/": "div", "%": "mod" };

  class AIError extends Error { constructor(msg, line) { super(msg); this.line = line; } }
  // FA.EXE (0x4670e0) has only 5 AI variables, %a..%e; any other one stops the game
  // with "Chuck-Talk error: Expecting var left of '='".
  function varIndex(v) {
    const n = v.toLowerCase().charCodeAt(1) - 97;
    if (n < 0 || n > 4) throw new AIError(v + ": FA only has variables %a..%e");
    return n;
  }

  // latin1 <-> string, so byte offsets equal string offsets
  const bytesToStr = b => { let s = ""; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode.apply(null, b.subarray(i, i + 8192)); return s; };
  const strToBytes = s => { const b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i) & 255; return b; };

  // .if/.else/.endif expansion. Returns [{n, off, text, src}] (src = 0-based source line).
  function preprocess(text) {
    const lines = text.split("\n"); if (lines.length && lines[lines.length - 1] === "") lines.pop();
    const out = [], stack = []; let n = 0;
    const lab = () => "_ai" + String(++n).padStart(6, "0");
    lines.forEach((raw, si) => {
      const t = raw.replace(/\r$/, ""), low = t.trim().toLowerCase();
      if (low.startsWith(".if")) {
        const lt = lab(), lf = lab(); stack.push(lf);
        const i = t.toLowerCase().indexOf(".if");
        out.push([t.slice(0, i) + "if" + t.slice(i + 3) + " goto " + lt, si], ["goto " + lf, si], [lt + ":", si]);
      } else if (low.startsWith(".else")) {
        if (!stack.length) throw new AIError(".else without .if", si + 1);
        const le = lab(); out.push(["goto " + le, si], [stack[stack.length - 1] + ":", si]); stack[stack.length - 1] = le;
      } else if (low.startsWith(".endif")) {
        if (!stack.length) throw new AIError(".endif without .if", si + 1);
        out.push([stack.pop() + ":", si]);
      } else out.push([t, si]);
    });
    if (stack.length) throw new AIError("missing .endif", lines.length);
    let off = 0;
    return out.map(([t, si], i) => { const r = { n: i + 1, off, text: t, src: si }; off += t.length + 2; return r; });
  }

  // tokens: {k: str|var|num|op|id, v, s (start col), e (end col)}
  const TOK = /\s*(?:("[^"]*")|(%[A-Za-z])(?![A-Za-z0-9_])|(-?\d+)|(\|\||&&|==|!=|<=|>=|[<>+\-*/%=:])|([A-Za-z_][A-Za-z0-9_]*)|(,)|(\S))/y;
  const KINDS = [null, "str", "var", "num", "op", "id", "comma", "bad"];
  function commentStart(s) { let q = false; for (let i = 0; i < s.length; i++) { const c = s[i]; if (c === '"') q = !q; else if (c === ";" && !q) return i; } return -1; }
  function tokenize(s, keepComma) {
    const c = commentStart(s); const body = c < 0 ? s : s.slice(0, c);
    const toks = []; TOK.lastIndex = 0; let m;
    while (TOK.lastIndex < body.length && (m = TOK.exec(body))) {
      let k = 0; for (let i = 1; i < m.length; i++) if (m[i] !== undefined) { k = i; break; }
      if (!k) break;
      const v = m[k], e = TOK.lastIndex, kind = KINDS[k];
      if (kind === "bad") throw new AIError("bad character " + JSON.stringify(v));
      if (kind === "comma" && !keepComma) continue;
      toks.push({ k: kind, v, s: e - v.length, e });
    }
    return toks;
  }

  class Compiler {
    constructor() { this.code = []; this.labels = {}; this.fix = []; this.calls = []; this.names = new Set(); this.map = []; }
    b(...x) { for (const v of x) this.code.push(v & 255); }
    u16(v) { this.b(v, v >> 8); }
    i32(v) { this.b(v, v >> 8, v >> 16, v >> 24); }
    op(n) { this.b(OP[n]); }
    ref(l) { this.fix.push([this.code.length, l.toLowerCase()]); this.u16(0); }
    call(name) { this.op("call"); this.calls.push([this.code.length, name]); this.names.add(name); this.i32(0); }
    num(v) {
      if (v >= -128 && v <= 127) { this.op("push8"); this.b(v); }
      else if (v >= -32768 && v <= 32767) { this.op("push16"); this.u16(v); }
      else { this.op("push32"); this.i32(v | 0); }
    }
    unary(t) {
      if (!t.length) throw new AIError("expression expected");
      const x = t[0], lv = x.v.toLowerCase();
      if (x.k === "id" && UNARY[lv]) { t.shift(); return ["u", UNARY[lv], this.unary(t)]; }
      t.shift();
      if (x.k === "num") return ["n", parseInt(x.v, 10)];
      if (x.k === "var") return ["v", varIndex(x.v)];
      if (x.k === "str") return ["s", x.v.slice(1, -1)];
      if (x.k === "id") return lv === "any" ? ["n", ANY] : ["e", lv];
      throw new AIError("unexpected " + JSON.stringify(x.v));
    }
    expr(t, lvl = 0) {
      if (lvl === LEVELS.length) return this.unary(t);
      const terms = [this.expr(t, lvl + 1)], ops = [];
      while (t.length && t[0].k === "op" && LEVELS[lvl].includes(t[0].v)) { ops.push(t.shift().v); terms.push(this.expr(t, lvl + 1)); }
      // FA's compiler groups n terms as (first k) op (rest), k = largest power of two below n
      const build = (lo, hi) => {
        const n = hi - lo; if (n === 1) return terms[lo];
        let k = 1; while (k * 2 < n) k *= 2;
        return ["b", BINOP[ops[lo + k - 1]], build(lo, lo + k), build(lo + k, hi)];
      };
      return build(0, terms.length);
    }
    gen(e) {
      switch (e[0]) {
        case "n": this.num(e[1]); break;
        case "v": this.op("load"); this.b(e[1]); break;
        case "s": this.op("str"); for (let i = 0; i < e[1].length; i++) this.b(e[1].charCodeAt(i)); this.b(0); break;
        case "e": this.call("_CTEval_" + e[1]); break;
        case "u": this.gen(e[2]); this.op(e[1]); break;
        case "b": this.gen(e[3]); this.gen(e[2]); this.op(e[1]); break;
      }
    }
    stmt(t) {
      const x = t[0], lv = x.v.toLowerCase();
      if (x.k === "id" && lv === "if") {
        t.shift(); this.gen(this.expr(t));
        if (!t.length) throw new AIError("statement expected after if condition");
        this.op("jz"); const p = this.code.length; this.u16(0);
        this.stmt(t);
        this.code[p] = this.code.length & 255; this.code[p + 1] = this.code.length >> 8;
        return;
      }
      if (x.k === "id" && lv === "goto") {
        t.shift(); if (!t.length || t[0].k !== "id") throw new AIError("goto needs a label");
        this.op("jmp"); this.ref(t.shift().v);
      } else if (x.k === "id" && lv === "switch") {
        t.shift(); this.gen(this.expr(t));
        const labs = []; while (t.length && t[0].k === "id") labs.push(t.shift().v);
        this.op("switch"); this.b(labs.length); for (const l of labs) this.ref(l);
      } else if (x.k === "var") {
        t.shift(); if (!t.length || t[0].v !== "=") throw new AIError("= expected");
        t.shift(); this.gen(this.expr(t)); this.op("store"); this.b(varIndex(x.v));
      } else if (x.k === "id") {
        t.shift(); const args = []; while (t.length) args.push(this.expr(t));
        for (let i = args.length - 1; i >= 0; i--) this.gen(args[i]);
        this.call("_CTDo_" + lv); this.op("pop");
      } else throw new AIError("statement expected, got " + JSON.stringify(x.v));
      if (t.length) throw new AIError("extra text: " + t.map(z => z.v).join(" "));
    }
    line(L) {
      const start = this.code.length;
      if (/^\s*#/.test(L.text)) { this.op("line"); this.u16(L.n); this.u16(L.off); }
      else {
        let t = tokenize(L.text);
        while (t.length >= 2 && t[0].k === "id" && t[1].v === ":" && t[1].k === "op") {
          const nm = t[0].v.toLowerCase();
          if (nm in this.labels) throw new AIError("label " + nm + " defined twice");
          this.labels[nm] = this.code.length; t = t.slice(2);
        }
        if (t.length) { this.op("line"); this.u16(L.n); this.u16(L.off); this.stmt(t); }
      }
      if (this.code.length > start) this.map.push({ src: L.src, n: L.n, a: start, b: this.code.length });
    }
    finish() {
      this.op("end");
      for (const [p, l] of this.fix) {
        if (!(l in this.labels)) throw new AIError("undefined label " + l, this.fixLine && this.fixLine[p]);
        this.code[p] = this.labels[l] & 255; this.code[p + 1] = this.labels[l] >> 8;
      }
      this.b(...SIG);
    }
  }

  // text (latin1 string, any line ending) -> {bi: Uint8Array, map, labels, names, code}
  function compile(text, timestamp) {
    let pre;
    try { pre = preprocess(text); } catch (e) { if (e instanceof AIError && e.line) e.message = "line " + e.line + ": " + e.message; throw e; }
    const c = new Compiler(); c.fixLine = {};
    for (const L of pre) {
      const nf = c.fix.length;
      try { c.line(L); } catch (e) { if (e instanceof AIError) { e.line = L.src + 1; e.message = "line " + (L.src + 1) + ": " + e.message; } throw e; }
      for (let i = nf; i < c.fix.length; i++) c.fixLine[c.fix[i][0]] = L.src + 1;
    }
    try { c.finish(); } catch (e) { if (e instanceof AIError && e.line) e.message = "line " + e.line + ": " + e.message; throw e; }
    const names = [...c.names].sort((a, b) => a < b ? -1 : a > b ? 1 : 0);
    const bi = buildPL(Uint8Array.from(c.code), c.calls, names, timestamp);
    return { bi, map: c.map, labels: c.labels, names, code: Uint8Array.from(c.code), pre };
  }

  const al = (x, a) => Math.ceil(x / a) * a;
  const DOSX = (() => { const b = new Uint8Array(0x200); [0x44, 0x58, 0, 0, 0, 0, 1, 0, 0x10, 0, 6, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1].forEach((v, i) => b[i] = v); return b; })();
  const MZ = "4d5a80000100000004000000ffff0000b80000000000000040000000000000000000000000000000000000000000000000000000000000000000000080000000" +
    "0e1fba0e00b409cd21b8014ccd21546869732070726f6772616d2063616e6e6f742062652072756e20696e20444f53206d6f64652e0d0d0a2400000000000000";

  function buildPL(bc, calls, names, timestamp) {
    const CODE_VA = 0x1000, n = names.length, tstart = al(bc.length, 16);
    const thunk = {}; names.forEach((nm, i) => thunk[nm] = CODE_VA + tstart + 6 * i);
    const codeLen = tstart + 6 * n, idataVA = al(CODE_VA + codeLen, 0x1000);
    const ilt = idataVA + 0x28, iat = ilt + 4 * (n + 2), dll = iat + 4 * (n + 2), hn = al(dll + 9, 2);
    const hints = [], ents = [];
    for (const nm of names) { ents.push(hn + hints.length); hints.push(0, 0); for (const ch of nm) hints.push(ch.charCodeAt(0)); hints.push(0); if (hints.length & 1) hints.push(0); }
    const idata = new Uint8Array(hn + hints.length - idataVA), idv = new DataView(idata.buffer);
    idv.setUint32(0, ilt, true); idv.setUint32(12, dll, true); idv.setUint32(16, iat, true);
    ents.forEach((e, i) => { idv.setUint32(ilt - idataVA + 4 * i, e, true); idv.setUint32(iat - idataVA + 4 * i, e, true); });
    "main.dll".split("").forEach((ch, i) => idata[dll - idataVA + i] = ch.charCodeAt(0));
    idata.set(hints, hn - idataVA);
    const code = new Uint8Array(codeLen), cdv = new DataView(code.buffer); code.set(bc);
    names.forEach((nm, i) => { code[tstart + 6 * i] = 0xff; code[tstart + 6 * i + 1] = 0x25; cdv.setUint32(tstart + 6 * i + 2, iat + 4 * i, true); });
    for (const [p, nm] of calls) cdv.setUint32(p, thunk[nm], true);
    const rel = calls.map(([p]) => CODE_VA + p).concat(names.map((_, i) => CODE_VA + tstart + 6 * i + 2)).sort((a, b) => a - b);
    const reloc = [];
    const pages = [...new Set(rel.map(r => r & ~0xfff))].sort((a, b) => a - b);
    for (const pg of pages) {
      const es = rel.filter(r => (r & ~0xfff) === pg).map(r => 0x3000 | (r & 0xfff)); if (es.length & 1) es.push(0);
      const sz = 8 + 2 * es.length; reloc.push(pg & 255, pg >> 8 & 255, pg >> 16 & 255, pg >>> 24, sz & 255, sz >> 8, 0, 0);
      for (const e of es) reloc.push(e & 255, e >> 8);
    }
    const codeRP = 0x400, codeRS = al(code.length, 0x200), idataRP = codeRP + codeRS, idataRS = al(idata.length, 0x200);
    const relocRP = idataRP + idataRS, dosxRP = al(relocRP + Math.max(reloc.length, 1), 0x1000), relocRS = dosxRP - relocRP;
    const relocVA = al(idataVA + idata.length, 0x1000), dosxVA = al(relocVA + relocRS, 0x1000), sizeImage = dosxVA + 0x1000;
    const f = new Uint8Array(dosxRP + 0x200), dv = new DataView(f.buffer);
    for (let i = 0; i < 0x80; i++) f[i] = parseInt(MZ.substr(i * 2, 2), 16);
    const ts = timestamp == null ? Math.floor(Date.now() / 1000) : timestamp;
    f.set([0x50, 0x4c, 0, 0], 0x80); dv.setUint16(0x84, 0x14c, true); dv.setUint16(0x86, 4, true); dv.setUint32(0x88, ts >>> 0, true);
    dv.setUint16(0x94, 0xe0, true); dv.setUint16(0x96, 0xa18e, true);
    const o = 0x98;
    dv.setUint16(o, 0x10b, true); f[o + 2] = 2; f[o + 3] = 0x17; dv.setUint32(o + 4, code.length, true); dv.setUint32(o + 8, 0x1000 + relocRS, true);
    dv.setUint32(o + 20, CODE_VA, true); dv.setUint32(o + 24, idataVA, true); dv.setUint32(o + 32, 0x1000, true); dv.setUint32(o + 36, 0x200, true);
    dv.setUint16(o + 40, 1, true); dv.setUint16(o + 48, 3, true); dv.setUint16(o + 50, 10, true); dv.setUint32(o + 56, sizeImage, true);
    dv.setUint32(o + 60, 0x400, true); dv.setUint16(o + 68, 0x42, true); dv.setUint32(o + 80, 0x100000, true); dv.setUint32(o + 84, 0x1000, true);
    dv.setUint32(o + 92, 16, true);
    dv.setUint32(o + 96 + 8, idataVA, true); dv.setUint32(o + 96 + 12, 0x28, true);
    dv.setUint32(o + 96 + 40, relocVA, true); dv.setUint32(o + 96 + 44, reloc.length, true);
    const secs = [["CODE", code.length, CODE_VA, codeRS, codeRP, 0xe0000020], [".idata", idata.length, idataVA, idataRS, idataRP, 0xc0000040],
      [".reloc", relocRS, relocVA, relocRS, relocRP, 0x42000040], ["$$DOSX", 0x200, dosxVA, 0x200, dosxRP, 0x42000040]];
    secs.forEach(([nm, vs, va, rs, rp, ch], i) => {
      const s = o + 224 + 40 * i; for (let j = 0; j < nm.length; j++) f[s + j] = nm.charCodeAt(j);
      dv.setUint32(s + 8, vs, true); dv.setUint32(s + 12, va, true); dv.setUint32(s + 16, rs, true); dv.setUint32(s + 20, rp, true); dv.setUint32(s + 36, ch, true);
    });
    f.set(code, codeRP); f.set(idata, idataRP); f.set(reloc, relocRP); f.set(DOSX, dosxRP);
    return f;
  }

  // .BI -> [{o, op, arg, call?, line?, off?, targets?}] plus names
  function disassemble(bi) {
    const dv = new DataView(bi.buffer, bi.byteOffset, bi.byteLength);
    if (bi[0] !== 0x4d || bi[1] !== 0x5a) throw new Error("not an MZ/PL file");
    const pe = dv.getUint32(0x3c, true), nsec = dv.getUint16(pe + 6, true), optsz = dv.getUint16(pe + 20, true), secs = {};
    for (let i = 0; i < nsec; i++) {
      const s = pe + 24 + optsz + 40 * i; let nm = ""; for (let j = 0; j < 8 && bi[s + j]; j++) nm += String.fromCharCode(bi[s + j]);
      secs[nm] = { vs: dv.getUint32(s + 8, true), va: dv.getUint32(s + 12, true), rs: dv.getUint32(s + 16, true), rp: dv.getUint32(s + 20, true) };
    }
    if (!secs.CODE || !secs[".idata"]) throw new Error("no CODE/.idata section");
    const C = secs.CODE, I = secs[".idata"], code = bi.subarray(C.rp, C.rp + C.vs);
    const rd = va => I.rp + va - I.va, iat = dv.getUint32(rd(I.va) + 16, true), imp = {};
    for (let i = 0; ; i++) {
      const e = dv.getUint32(rd(iat) + 4 * i, true); if (!e) break;
      let s = "", p = rd(e) + 2; while (bi[p]) s += String.fromCharCode(bi[p++]); imp[iat + 4 * i] = s;
    }
    const cdv = new DataView(code.buffer, code.byteOffset, code.byteLength), thunks = {};
    for (let o = 0; o + 6 <= code.length; o++) if (code[o] === 0xff && code[o + 1] === 0x25) { const a = cdv.getUint32(o + 2, true); if (imp[a]) thunks[C.va + o] = imp[a]; }
    const out = []; let o = 0;
    while (o < code.length) {
      const b = code[o], op = OPNAME[b] || "?" + b.toString(16).padStart(2, "0"), r = { o, op }; let sz = 1;
      switch (op) {
        case "push32": r.arg = cdv.getInt32(o + 1, true); sz = 5; break;
        case "push16": r.arg = cdv.getInt16(o + 1, true); sz = 3; break;
        case "push8": r.arg = cdv.getInt8(o + 1); sz = 2; break;
        case "store": case "load": r.arg = "%" + String.fromCharCode(97 + code[o + 1]); sz = 2; break;
        case "str": { let e = o + 1, s = ""; while (e < code.length && code[e]) s += String.fromCharCode(code[e++]); r.arg = JSON.stringify(s); sz = e + 1 - o; break; }
        case "jmp": case "jz": r.arg = cdv.getUint16(o + 1, true); sz = 3; break;
        case "switch": { const k = code[o + 1]; r.targets = []; for (let i = 0; i < k; i++) r.targets.push(cdv.getUint16(o + 2 + 2 * i, true)); sz = 2 + 2 * k; break; }
        case "call": { const t = cdv.getUint32(o + 1, true); r.arg = thunks[t] || "0x" + t.toString(16); sz = 5; break; }
        case "line": r.line = cdv.getUint16(o + 1, true); r.off = cdv.getUint16(o + 3, true); sz = 5; break;
      }
      r.size = sz; r.bytes = code.subarray(o, o + sz); out.push(r); o += sz;
      if (op === "end" || op[0] === "?") break;
    }
    return { ops: out, names: Object.values(imp), timestamp: dv.getUint32(pe + 8, true) };
  }

  function fmtOp(r) {
    const h = v => v.toString(16).padStart(4, "0");
    if (r.op === "line") return "line    " + r.line + " @" + r.off;
    if (r.op === "jmp" || r.op === "jz") return (r.op + "      ").slice(0, 8) + h(r.arg);
    if (r.op === "switch") return "switch  " + r.targets.map(h).join(" ");
    return r.arg === undefined ? r.op : (r.op + "        ").slice(0, 8) + r.arg;
  }

  const api = { OP, OPNAME, SIG, AIError, preprocess, tokenize, commentStart, compile, buildPL, disassemble, fmtOp, bytesToStr, strToBytes };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.FAAI = api;
})(typeof self !== "undefined" ? self : this);
