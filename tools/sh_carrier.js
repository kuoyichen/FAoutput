// SH carrier / landing table (the F2 collision table) read and write, for the SH Editor "Carrier" mode.
// CODE+0x0E `F2 00 rel16` -> table at CODE+0x12+rel: dword radius (x256), 6 x i16 bounding box (x0 x1 up0 up1 fwd0 fwd1),
// then 14-byte records `flag id x0 x1 up0 up1 fwd0 fwd1` (i16, SH vertex units x the SH scale = feet), ended by a byte
// without 0x80. flag 0x80 = solid box, 0xC0 = named point. FA.EXE looks named points up by id (0x42E100):
// 0x11 take-off spot (also the re-arm point), 0x12-0x15 arresting wires, 0x13 heli landing point, 0x17 take-off heading,
// 0x18 landing heading (first value = degrees x 182, + = starboard), 0x19.. parking spots (consecutive, max 10 with the
// auto-taxi fix), 0x23 take-off direction point. Boxes: 0x10 landable top, 0x0F stern, 0x24 solid.
// Saving rewrites the table in place; with more records than the file had it moves to the end of CODE (see write).
(function (root) {
  const peCode = u8 => {
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (u8[0] !== 0x4D || u8[1] !== 0x5A) return { ro: 0x400, vs: u8.length - 0x400 };
    const p = dv.getUint32(0x3C, true), ns = dv.getUint16(p + 6, true), opt = dv.getUint16(p + 20, true);
    for (let i = 0; i < ns; i++) {
      const s = p + 24 + opt + 40 * i; let nm = ""; for (let k = 0; k < 8 && u8[s + k]; k++) nm += String.fromCharCode(u8[s + k]);
      if (nm === "CODE") { const vs = dv.getUint32(s + 8, true), rs = dv.getUint32(s + 16, true), ro = dv.getUint32(s + 20, true); return { ro, vs: Math.min(vs, rs || vs, u8.length - ro) }; }
    }
    return null;
  };
  const key = r => r.flag + "," + r.id + "," + r.v.map(Math.round).join(",");
  function parse(u8) {
    const pe = peCode(u8); if (!pe) return null;
    const c = u8.subarray(pe.ro, pe.ro + pe.vs), dv = new DataView(c.buffer, c.byteOffset, c.byteLength);
    if (c.length < 0x14 || c[0x0E] !== 0xF2 || c[0x0F] !== 0) return null;
    const t = 0x12 + dv.getUint16(0x10, true); if (t < 0 || t + 16 > c.length) return null;
    const radius = dv.getInt32(t, true), bbox = []; for (let k = 0; k < 6; k++) bbox.push(dv.getInt16(t + 4 + 2 * k, true));
    const recs = []; let o = t + 16;
    while (o + 14 <= c.length && (c[o] & 0x80)) {
      const v = []; for (let k = 0; k < 6; k++) v.push(dv.getInt16(o + 2 + 2 * k, true));
      recs.push({ flag: c[o], id: c[o + 1], v }); o += 14;
    }
    return { at: pe.ro + t, radius, bbox, recs, cap: recs.length, orig: new Set(recs.map(key)) };
  }
  // PE section headers (file offsets of their fields), for growing CODE
  function sections(u8) {
    const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
    if (u8[0] !== 0x4D || u8[1] !== 0x5A) return null;
    const p = dv.getUint32(0x3C, true), ns = dv.getUint16(p + 6, true), opt = dv.getUint16(p + 20, true), out = [];
    for (let i = 0; i < ns; i++) {
      const h = p + 24 + opt + 40 * i; let nm = ""; for (let k = 0; k < 8 && u8[h + k]; k++) nm += String.fromCharCode(u8[h + k]);
      out.push({ h, name: nm, vs: dv.getUint32(h + 8, true), va: dv.getUint32(h + 12, true), rs: dv.getUint32(h + 16, true), ro: dv.getUint32(h + 20, true) });
    }
    return out;
  }
  // write T (from parse, edited) into the file bytes and return them; the bounding box grows to hold boxes that were
  // edited or added. More records than the file had: the table moves to the end of CODE (CODE+0x10 points at it),
  // CODE's virtual size grows into the room before the next section, and the file grows by 512-byte steps if needed
  // (later sections only move in the file; their addresses stay).
  function write(u8, T) {
    if (!T) return u8;
    let out = u8, at = T.at;
    const b = T.bbox.slice();
    for (const r of T.recs) if (!(r.flag & 0x40) && !(T.orig && T.orig.has(key(r)))) for (let a = 0; a < 3; a++) { b[2 * a] = Math.min(b[2 * a], r.v[2 * a]); b[2 * a + 1] = Math.max(b[2 * a + 1], r.v[2 * a + 1]); }
    if (T.recs.length > T.cap) {
      const S = sections(out); if (!S) throw new Error("not a PE file");
      const code = S.find(s => s.name === "CODE"), next = S.filter(s => s.va > code.va).reduce((m, s) => Math.min(m, s.va), Infinity);
      const start = (code.vs + 1) & ~1, end = start + 16 + 14 * T.recs.length + 1;
      if (code.va + end > next) throw new Error(`no room for ${T.recs.length} records before the next section`);
      if (start - 0x12 > 0xFFFF) throw new Error("CODE is too long for the table pointer");
      if (end > code.rs) {   // grow the file: insert zero bytes at the end of CODE's raw data, move later sections
        const add = Math.ceil((end - code.rs) / 512) * 512, ins = code.ro + code.rs, g = new Uint8Array(out.length + add);
        g.set(out.subarray(0, ins), 0); g.set(out.subarray(ins), ins + add); out = g;
        const dv0 = new DataView(out.buffer);
        dv0.setUint32(code.h + 16, code.rs + add, true);
        for (const s of S) if (s !== code && s.ro >= ins) dv0.setUint32(s.h + 20, s.ro + add, true);
      }
      const dv1 = new DataView(out.buffer, out.byteOffset, out.byteLength);
      dv1.setUint32(code.h + 8, Math.max(code.vs, end), true);
      at = code.ro + start;
      dv1.setInt32(at, T.radius, true);
      dv1.setUint16(code.ro + 0x10, start - 0x12, true);
    }
    const dv = new DataView(out.buffer, out.byteOffset, out.byteLength);
    for (let k = 0; k < 6; k++) dv.setInt16(at + 4 + 2 * k, b[k], true);
    let o = at + 16;
    for (const r of T.recs) {
      out[o] = r.flag; out[o + 1] = r.id;
      for (let k = 0; k < 6; k++) dv.setInt16(o + 2 + 2 * k, Math.max(-32768, Math.min(32767, Math.round(r.v[k]))), true);
      o += 14;
    }
    if (at !== T.at) out[o] = 0;   // the moved table ends with a 0 flag
    else if (T.recs.length < T.cap) out.fill(0, o, at + 16 + 14 * T.cap);   // freed slots: a 0 flag ends the table
    return out;
  }
  // the most records this file can hold (in place, or moved to the end of CODE)
  function room(u8, T) {
    const S = T && sections(u8); if (!S) return T ? T.cap : 0;
    const code = S.find(s => s.name === "CODE"); if (!code) return T.cap;
    const next = S.filter(s => s.va > code.va).reduce((m, s) => Math.min(m, s.va), Infinity), start = (code.vs + 1) & ~1;
    const n = Math.floor((Math.min(next - code.va, 0xFFFF + 0x12 + 16) - start - 17) / 14);
    return Math.max(T.cap, Math.min(n, 255));
  }
  const HEADING = new Set([0x17, 0x18]);
  function role(r) {
    const id = r.id;
    if (!(r.flag & 0x40)) return id === 0x10 ? "deck" : id === 0x0F ? "stern" : id === 0x24 ? "solid" : "box";
    if (HEADING.has(id)) return "heading";
    if (id === 0x11) return "takeoff";
    if (id >= 0x12 && id <= 0x15) return "wire";
    if (id >= 0x19 && id <= 0x22) return "spot";
    if (id === 0x23) return "launchDir";
    return "point";
  }
  const NAMES = {
    deck: ["Landable deck", "可降落甲板"], stern: ["Stern (crash)", "艉端（撞毀）"], solid: ["Solid", "實體（撞毀）"], box: ["Box", "盒子"],
    heading: ["", ""], takeoff: ["Take-off spot", "起飛點"], wire: ["Arresting wire", "攔截索"], spot: ["Parking spot", "停機位"],
    launchDir: ["Take-off direction", "起飛方向點"], point: ["Point", "點"],
  };
  function name(r, zh) {
    const k = role(r), z = zh ? 1 : 0;
    if (k === "heading") return r.id === 0x17 ? (zh ? "起飛方向" : "Take-off heading") : (zh ? "降落方向" : "Landing heading");
    if (k === "spot") return NAMES.spot[z] + " " + (r.id - 0x18);
    if (k === "wire") return NAMES.wire[z] + " " + (r.id - 0x11) + (r.id === 0x13 ? (zh ? "（也是直升機降落點）" : " (also heli landing)") : "");
    return NAMES[k][z];
  }
  // consecutive parking spots from 0x19, and things FA needs
  function check(T, zh) {
    const ids = new Set(T.recs.filter(r => r.flag & 0x40).map(r => r.id)), w = [];
    const carrier = T.recs.some(r => (r.flag & 0x40) ? [0x11, 0x13, 0x17, 0x18].includes(r.id) : r.id === 0x10);
    let n = 0; while (ids.has(0x19 + n) && n < 10) n++;
    const extra = [...ids].filter(i => i >= 0x19 && i <= 0x22 && i >= 0x19 + n);
    if (carrier) for (const [i, en, cn] of [[0x11, "take-off spot 0x11", "起飛點 0x11"], [0x13, "landing point 0x13", "降落點 0x13"], [0x17, "take-off heading 0x17", "起飛方向 0x17"], [0x18, "landing heading 0x18", "降落方向 0x18"]])
      if (!ids.has(i)) w.push(zh ? `缺少${cn}` : `no ${en}`);
    if (extra.length) w.push(zh ? `停機位沒有連號：${extra.map(i => "0x" + i.toString(16).toUpperCase()).join("、")} 不會被用到（FA 從 0x19 連續往下找）` : `parking spots not consecutive: ${extra.map(i => "0x" + i.toString(16).toUpperCase()).join(", ")} are never used (FA counts from 0x19 up)`);
    if (carrier && !T.recs.some(r => !(r.flag & 0x40) && r.id === 0x10)) w.push(zh ? "沒有可降落甲板（id 0x10 的盒子）" : "no landable deck (box id 0x10)");
    return { spots: n, warn: w };
  }
  root.SHCarrier = { parse, write, room, role, name, check, HEADING };
  if (typeof module !== "undefined") module.exports = root.SHCarrier;
})(typeof self !== "undefined" ? self : globalThis);
