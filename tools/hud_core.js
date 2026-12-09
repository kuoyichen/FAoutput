// hud_core.js: read / write Fighters Anthology cockpit .HUD files and draw HUD .PIC art.
// Used by tools/hud_editor.html and tools/test_hud_core.cjs. Format notes: skill/FA_HUD.MD.
//
// A .HUD file is a 4608-byte PE container; its CODE section holds one fixed 699-byte record.
// FA.EXE copies the first 690 bytes to 0x521360 (0x406193, rep movsd 0xAC + movsw) and reads the
// fields below by absolute address, so every offset here is "CODE offset" = address - 0x521360.
// Fields marked sc:"x"/"y" are shifted left by the resolution shift at load (0x40642f...):
// shift x = 1 when the screen is wider than 320, shift y = 1 when taller than 240 (0x47a5a0), so they
// are in 320x200 units and doubled at 640x480 / 800x600. Per-set fields (low / H / S) are raw pixels.
(function (root) {
  "use strict";
  const N = (en, zh) => ({ en, zh });
  // t: name13 = 12 chars + NUL, char8 = 7 chars + NUL, s16, u8, u32, s32
  // c: true = use found in FA.EXE, false = guessed meaning
  const F = [];
  const add = (o, t, k, g, l, x = {}) => F.push(Object.assign({ o, t, k, g, l, c: true }, x));
  // --- cockpit art --------------------------------------------------------------------------
  add(0x00, "u8", "flag0", "weapon", N("Always NAV: 1 = HUD stays in NAV/ILS, never shows weapon modes (all factory files 0)", "永遠 NAV：1 = HUD 只顯示 NAV/ILS，不顯示武器模式（原廠都是 0）"));
  const SETS = [["low", "320×200", 0x01, 0x28], ["h", "640×480", 0x0E, 0x2C], ["s", "800×600", 0x1B, 0x30]];
  for (const [s, res, no, ao] of SETS) {
    add(no, "name13", "art_" + s, "art", N(`Cockpit art PIC, ${res}`, `座艙圖 PIC，${res}`));
    add(ao, "s16", "ax_" + s, "art", N(`Art anchor x, ${res} (art pixel at the HUD centre)`, `座艙圖錨點 x，${res}（對準 HUD 中心的圖上像素）`));
    add(ao + 2, "s16", "ay_" + s, "art", N(`Art anchor y, ${res}`, `座艙圖錨點 y，${res}`));
  }
  // --- fonts / colour -------------------------------------------------------------------------
  add(0x38, "name13", "font_hud", "font", N("HUD font base name (+ res digits, e.g. hud → HUD01.FNT)", "HUD 字型名稱（加解析度數字，例如 hud → HUD01.FNT）"));
  add(0x51, "name13", "font_sym", "font", N("HUD symbol font base name (hudsym → HUDSYM01.FNT)", "HUD 符號字型名稱（hudsym → HUDSYM01.FNT）"));
  add(0x297, "name13", "font_win", "font", N("Window font name", "視窗字型名稱"), { c: false });
  add(0x72, "u8", "color", "font", N("HUD colour (palette index, set before HUD drawing)", "HUD 顏色（色號，畫 HUD 前設定）"));
  add(0x73, "u8", "b73", "font", N("Byte @73 (not read by FA.EXE)", "位元組 @73（FA.EXE 沒有讀）"), { c: false });
  // --- HUD boxes ------------------------------------------------------------------------------
  const box = (o, k, en, zh, conf) => {
    add(o, "s16", k + "_x", "box", N(en + " x", zh + " x"), { sc: "x", c: conf });
    add(o + 2, "s16", k + "_y", "box", N(en + " y", zh + " y"), { sc: "y", c: conf });
    add(o + 4, "s16", k + "_w", "box", N(en + " width", zh + " 寬"), { sc: "x", c: conf });
    add(o + 6, "s16", k + "_h", "box", N(en + " height", zh + " 高"), { sc: "y", c: conf });
  };
  box(0x62, "box1", "HUD box (from HUD centre)", "HUD 框（相對 HUD 中心）", true);
  box(0x6A, "box2", "Second box", "第二個框", false);
  box(0x231, "box3", "Low-altitude box", "低空框", false);
  add(0x23E, "s16", "alt3", "box", N("Show box 3 below this value (altitude/256?)", "低於此值才顯示框 3（高度/256？）"), { c: false });
  // --- side panels ----------------------------------------------------------------------------
  add(0x138, "u32", "npanel", "panel", N("Number of rear-view mirrors (max 3)", "後照鏡數量（最多 3）"));
  const PN = ["L", "C", "R"];
  for (let si = 0; si < 3; si++) {
    const [s, res] = SETS[si];
    for (let i = 0; i < 3; i++) {
      add(0x13C + si * 39 + i * 13, "name13", `pn_${s}${i}`, "panel", N(`Mirror ${PN[i]} mask PIC, ${res}`, `後照鏡 ${PN[i]} 遮罩 PIC，${res}`));
      add(0x1B1 + si * 12 + i * 4, "s16", `px_${s}${i}`, "panel", N(`Mirror ${PN[i]} x, ${res} (top-left from HUD centre)`, `後照鏡 ${PN[i]} x，${res}（左上角相對 HUD 中心）`));
      add(0x1B3 + si * 12 + i * 4, "s16", `py_${s}${i}`, "panel", N(`Mirror ${PN[i]} y, ${res}`, `後照鏡 ${PN[i]} y，${res}`));
    }
  }
  // --- instrument blocks (tapes / scales; meaning guessed from the code shape) -----------------------
  const G3 = [
    [0x1E1, [["s32", "x", "x"], ["s32", "y", "y"], ["s32", "a"], ["s32", "b", "y"], ["s32", "c"], ["u8", "d"], ["u8", "e"]]],
    [0x1F7, [["s32", "x", "x"], ["s32", "y", "y"], ["s32", "a", "y"], ["u8", "b"], ["u8", "c"], ["s32", "d"], ["s32", "e", "y"], ["s32", "f"], ["u8", "g"], ["u8", "h"], ["u8", "i"]]],
    [0x214, [["s32", "x", "x"], ["s32", "y", "y"], ["s32", "a", "y"], ["u8", "b"], ["u8", "c"], ["s32", "d"], ["s32", "e", "y"], ["s32", "f"], ["u8", "g"], ["u8", "h"], ["u8", "i"]]],
  ];
  G3.forEach(([o0, list], gi) => {
    let o = o0;
    for (const [t, n, sc] of list) {
      const lab = n === "x" || n === "y" ? `position ${n}` : `value ${n}`, labz = n === "x" || n === "y" ? `位置 ${n}` : `數值 ${n}`;
      add(o, t, `g${gi + 1}_${n}`, "gauge", N(`Instrument ${gi + 1} ${lab}${sc ? " (scaled)" : ""} @${o.toString(16).toUpperCase()}`, `儀表 ${gi + 1} ${labz}${sc ? "（會縮放）" : ""} @${o.toString(16).toUpperCase()}`), { sc, c: n === "x" || n === "y" });
      o += t === "s32" ? 4 : 1;
    }
  });
  // --- texts / lamps --------------------------------------------------------------------------
  // HUD weapon mode (0x406e24..0x406f6c -> [0x521694]: 1 NAV, 2 ILS, 3 CCIP, 4 LCOS, 5 ARM, 6 HAB). For a bomb-type
  // store (JT flag 0x10): CCIP if 0x239 != 0, else HAB if 0x23A != 0, else plain ARM (MIG17.HUD: no CCIP).
  add(0x239, "u8", "ccip", "weapon", N("Bomb CCIP (1 = CCIP pipper, 0 = no CCIP)", "炸彈 CCIP（1 = 有 CCIP 落點，0 = 沒有）"));
  add(0x23A, "u8", "hab", "weapon", N("Level bombing HAB mode when there is no CCIP (bombers)", "沒有 CCIP 時用水平轟炸 HAB 模式（轟炸機）"));
  [0x23B, 0x23C, 0x23D, 0x240].forEach(o => add(o, "u8", "b" + o.toString(16), "text", N(`Option byte @${o.toString(16).toUpperCase()}`, `選項位元組 @${o.toString(16).toUpperCase()}`), { c: false }));
  add(0x241, "s16", "msg_x", "text", N("Message text x (from HUD centre, not scaled)", "訊息文字 x（相對 HUD 中心，不縮放）"));
  add(0x243, "s16", "msg_y", "text", N("Message text y", "訊息文字 y"));
  ["GEAR", "FLAP", "BRAKE", "HOOK"].forEach((w, i) => add(0x245 + i * 8, "char8", "lamp" + i, "text", N(`Status word ${i + 1} (${w})`, `狀態文字 ${i + 1}（${w}）`)));
  add(0x265, "s16", "lamp_x", "text", N("Status words x (one line each)", "狀態文字 x（每個一行）"), { sc: "x" });
  add(0x267, "s16", "lamp_y", "text", N("Status words y", "狀態文字 y"), { sc: "y" });
  [[0x269, "t1"], [0x26D, "t2"], [0x271, "t3"]].forEach(([o, k], i) => {
    add(o, "s16", k + "_x", "text", N(`Text ${i + 1} x`, `文字 ${i + 1} x`), { sc: "x" });
    add(o + 2, "s16", k + "_y", "text", N(`Text ${i + 1} y`, `文字 ${i + 1} y`), { sc: "y" });
  });
  add(0x275, "name13", "pic_p", "text", N("Extra PIC 1 (e.g. ~f14_p)", "其他 PIC 1（例如 ~f14_p）"));
  add(0x282, "name13", "pic_w", "text", N("Extra PIC 2 (e.g. ~f14_w)", "其他 PIC 2（例如 ~f14_w）"));
  // --- tail -----------------------------------------------------------------------------------
  // TARGET CAM MFD colours (FA.EXE 0x521608-0x52160A): art palette indices. The damage bar (0x43abf1) uses the
  // brightest of the three; titles/labels use them singly. Use a WHITE index (our HUDs: 15,15,15, idx 15 white).
  [0x2A8, 0x2A9, 0x2AA].forEach((o, i) => add(o, "u8", "tc" + (i + 1), "misc", N(`Target cam colour ${i + 1} (palette idx; bar = brightest of the 3) @${o.toString(16).toUpperCase()}`, `目標視窗顏色 ${i + 1}（調色盤編號；血條用三者中最亮的）@${o.toString(16).toUpperCase()}`)));
  [0x2B1].forEach(o => add(o, "u8", "b" + o.toString(16), "misc", N(`Byte @${o.toString(16).toUpperCase()}`, `位元組 @${o.toString(16).toUpperCase()}`), { c: false }));
  [0x2AB, 0x2AD, 0x2AF].forEach(o => add(o, "s16", "w" + o.toString(16), "misc", N(`Word @${o.toString(16).toUpperCase()}`, `字組 @${o.toString(16).toUpperCase()}`), { c: false }));

  const SIZE = { name13: 13, char8: 8, s16: 2, u8: 1, u32: 4, s32: 4 };
  const BYKEY = Object.fromEntries(F.map(f => [f.k, f]));

  function codeSection(u8) {
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (u8.length < 0x40 || u8[0] !== 0x4D || u8[1] !== 0x5A) throw new Error("not an FA .HUD file (no MZ header)");
    const pe = dv.getUint32(0x3C, true);
    if (pe + 24 > u8.length) throw new Error("bad PE header offset");
    const nsec = dv.getUint16(pe + 6, true), opt = dv.getUint16(pe + 20, true);
    for (let i = 0, s = pe + 24 + opt; i < nsec; i++, s += 40) {
      let nm = ""; for (let k = 0; k < 8 && u8[s + k]; k++) nm += String.fromCharCode(u8[s + k]);
      if (nm === "CODE") return { off: dv.getUint32(s + 20, true), size: dv.getUint32(s + 8, true) };
    }
    throw new Error("no CODE section");
  }

  function parseHUD(u8, name) {
    u8 = u8.slice();
    const cs = codeSection(u8);
    if (cs.size < 0x2B2) throw new Error(`CODE section is ${cs.size} bytes, expected 699`);
    const dv = new DataView(u8.buffer);
    const b = cs.off;
    const get = f => {
      if (typeof f === "string") f = BYKEY[f];
      const o = b + f.o;
      switch (f.t) {
        case "name13": case "char8": { let s = ""; for (let k = 0; k < SIZE[f.t] && u8[o + k]; k++) s += String.fromCharCode(u8[o + k]); return s; }
        case "s16": return dv.getInt16(o, true);
        case "u8": return u8[o];
        case "u32": return dv.getUint32(o, true);
        case "s32": return dv.getInt32(o, true);
      }
    };
    const set = (f, v) => {
      if (typeof f === "string") f = BYKEY[f];
      const o = b + f.o;
      switch (f.t) {
        case "name13": case "char8": {
          const n = SIZE[f.t]; v = String(v);
          if (v.length > n - 1) throw new Error(`"${v}" is longer than ${n - 1} characters`);
          if (!/^[\x20-\x7e]*$/.test(v)) throw new Error(`"${v}": plain ASCII only`);
          for (let k = 0; k < n; k++) u8[o + k] = k < v.length ? v.charCodeAt(k) : 0; return;
        }
        case "s16": dv.setInt16(o, clampInt(v, -32768, 32767), true); return;
        case "u8": u8[o] = clampInt(v, 0, 255); return;
        case "u32": dv.setUint32(o, clampInt(v, 0, 0xFFFFFFFF), true); return;
        case "s32": dv.setInt32(o, clampInt(v, -2147483648, 2147483647), true); return;
      }
    };
    return { name: name || "", u8, codeOff: b, codeSize: cs.size, get, set, bytes: () => u8.slice() };
  }
  function clampInt(v, lo, hi) {
    v = Math.round(Number(v)); if (!Number.isFinite(v)) throw new Error("not a number");
    if (v < lo || v > hi) throw new Error(`${v} is out of range ${lo}..${hi}`); return v;
  }

  // ---- HUD .PIC art ----------------------------------------------------------------------------
  // fmt 1: run list {y,x1,x2 int16, src u32} at u32@0x1A, ends with y = -1; uncovered = transparent.
  // palette u32@0x12 / size u32@0x16: 6-bit VGA RGB, replaces palette entries 0..n-1 when loaded.
  function parsePIC(u8, name) {
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (u8.length < 0x40) throw new Error((name || "PIC") + ": too short");
    const fmt = dv.getUint16(0, true), w = dv.getUint32(2, true), h = dv.getUint32(6, true);
    const po = dv.getUint32(0x0A, true), palo = dv.getUint32(0x12, true), paln = dv.getUint32(0x16, true);
    if (!w || !h || w > 8192 || h > 8192) throw new Error((name || "PIC") + `: bad size ${w}x${h}`);
    const idx = new Uint8Array(w * h), mask = new Uint8Array(w * h);
    if (fmt === 1) {
      let o = dv.getUint32(0x1A, true), n = 0;
      while (o + 10 <= u8.length) {
        const y = dv.getInt16(o, true); if (y === -1) break;
        const x1 = dv.getInt16(o + 2, true), x2 = dv.getInt16(o + 4, true), sp = dv.getUint32(o + 6, true);
        if (y >= 0 && y < h) for (let x = Math.max(0, x1); x <= x2 && x < w; x++) { idx[y * w + x] = u8[po + sp + x - x1]; mask[y * w + x] = 1; }
        o += 10; if (++n > 1e7) break;
      }
    } else {   // fmt 0: row table of absolute offsets at u32@0x22
      const rt = dv.getUint32(0x22, true);
      for (let r = 0; r < h; r++) {
        if (rt + r * 4 + 4 > u8.length) break;
        const ro = dv.getUint32(rt + r * 4, true);
        for (let x = 0; x < w && ro + x < u8.length; x++) { const v = u8[ro + x]; idx[r * w + x] = v; mask[r * w + x] = v !== 0xFF ? 1 : 0; }
      }
    }
    const pal = [];
    if (palo && paln) for (let i = 0; i + 2 < paln && palo + i + 2 < u8.length; i += 3) pal.push([u8[palo + i], u8[palo + i + 1], u8[palo + i + 2]].map(v => Math.round(v * 255 / 63)));
    return { name: name || "", fmt, w, h, idx, mask, pal };
  }
  // global palette: 768 bytes of 6-bit (or 8-bit) RGB -> [[r,g,b] x256]
  function readPAL(u8) {
    let max = 0; for (let i = 0; i < 768 && i < u8.length; i++) max = Math.max(max, u8[i]);
    const k = max <= 63 ? 255 / 63 : 1, out = [];
    for (let i = 0; i < 256; i++) out.push([0, 1, 2].map(c => Math.round((u8[i * 3 + c] || 0) * k)));
    return out;
  }
  // RGBA pixels of a PIC: entries 0..n-1 from the cockpit palette (the art's own, or the main art's
  // for panels that carry none), the rest from the global palette.
  function picRGBA(p, cockpitPal, globalPal) {
    const pal = (p.pal && p.pal.length ? p.pal : cockpitPal) || [];
    const out = new Uint8ClampedArray(p.w * p.h * 4);
    for (let i = 0; i < p.w * p.h; i++) {
      if (!p.mask[i]) continue;
      const v = p.idx[i], c = v < pal.length ? pal[v] : globalPal ? globalPal[v] : [v, v, v];
      out[i * 4] = c[0]; out[i * 4 + 1] = c[1]; out[i * 4 + 2] = c[2]; out[i * 4 + 3] = 255;
    }
    return out;
  }

  const api = { FIELDS: F, BYKEY, SETS, SIZE, parseHUD, codeSection, parsePIC, readPAL, picRGBA };
  root.FAHUD = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(globalThis);
