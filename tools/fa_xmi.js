// fa_xmi.js: Miles XMIDI (.XMI, FA music) reader, XMI -> standard MIDI file, and a small Web Audio player.
// XMI timing: 120 ticks per second; notes carry their duration instead of note-offs; no running status.
(function (G) {
  "use strict";
  const s4 = (u, o) => String.fromCharCode(u[o], u[o + 1], u[o + 2], u[o + 3]);
  const be32 = (u, o) => ((u[o] << 24) | (u[o + 1] << 16) | (u[o + 2] << 8) | u[o + 3]) >>> 0;
  function findEvnt(u) {   // first EVNT chunk inside FORM XDIR / CAT XMID / FORM XMID
    for (let o = 0; o + 8 <= u.length;) {
      const id = s4(u, o), len = be32(u, o + 4);
      if (id === "EVNT") return [o + 8, len];
      if (id === "FORM" || id === "CAT ") { o += 12; continue; }
      o += 8 + len + (len & 1);
    }
    throw new Error("No EVNT chunk: not an XMI file");
  }
  // -> { events: [{tick, d:[bytes]}] sorted, ticks } with explicit note-offs, 120 ticks/s
  function parse(u) {
    const [p0, len] = findEvnt(u), end = Math.min(u.length, p0 + len), ev = [];
    let p = p0, t = 0, seq = 0;
    const vlq = () => { let v = 0, b; do { b = u[p++]; v = (v << 7) | (b & 0x7f); } while (b & 0x80 && p < end); return v; };
    while (p < end) {
      while (p < end && u[p] < 0x80) t += u[p++];       // delay = sum of interval bytes
      if (p >= end) break;
      const st = u[p++], hi = st & 0xf0;
      if (hi === 0x90) {
        const n = u[p++], v = u[p++], dur = vlq();
        ev.push({ tick: t, seq: seq++, d: [st, n, v] });
        ev.push({ tick: t + dur, seq: seq++, off: 1, d: [0x80 | (st & 15), n, 0] });
      } else if (hi === 0x80 || hi === 0xa0 || hi === 0xb0 || hi === 0xe0) { ev.push({ tick: t, seq: seq++, d: [st, u[p++], u[p++]] }); }
      else if (hi === 0xc0 || hi === 0xd0) { ev.push({ tick: t, seq: seq++, d: [st, u[p++]] }); }
      else if (st === 0xff) {
        const ty = u[p++], l = vlq(), data = Array.from(u.subarray(p, p + l)); p += l;
        if (ty === 0x2f) break;
        if (ty !== 0x51) ev.push({ tick: t, seq: seq++, meta: ty, d: data });   // XMI tempo is not used for timing
      } else if (st === 0xf0 || st === 0xf7) { const l = vlq(); p += l; }
      else break;
    }
    ev.sort((a, b) => a.tick - b.tick || (b.off || 0) - (a.off || 0) || a.seq - b.seq);
    const ticks = ev.length ? ev[ev.length - 1].tick : 0;
    return { events: ev, ticks, seconds: ticks / 120 };
  }
  // standard MIDI file, format 0, 60 ticks per quarter at 120 bpm = 120 ticks/s
  function toMidi(u) {
    const { events } = parse(u), out = [];
    const vlqW = v => { const b = [v & 0x7f]; while ((v >>= 7)) b.unshift((v & 0x7f) | 0x80); out.push(...b); };
    out.push(0, 0xff, 0x51, 3, 0x07, 0xa1, 0x20);        // tempo 500000 us / quarter
    let last = 0;
    for (const e of events) {
      vlqW(e.tick - last); last = e.tick;
      if (e.meta != null) { out.push(0xff, e.meta); vlqW(e.d.length); out.push(...e.d); }
      else out.push(...e.d);
    }
    out.push(0, 0xff, 0x2f, 0);
    const hdr = [0x4d, 0x54, 0x68, 0x64, 0, 0, 0, 6, 0, 0, 0, 1, 0, 60, 0x4d, 0x54, 0x72, 0x6b,
      (out.length >>> 24) & 255, (out.length >>> 16) & 255, (out.length >>> 8) & 255, out.length & 255];
    return new Uint8Array([...hdr, ...out]);
  }

  // ---- tiny General-MIDI-ish synth: oscillator per note, waveform by program family, noise drums
  const WAVE = p => p < 8 ? "triangle" : p < 16 ? "sine" : p < 24 ? "square" : p < 32 ? "sawtooth" : p < 40 ? "triangle"
    : p < 56 ? "sawtooth" : p < 64 ? "square" : p < 80 ? "sine" : p < 96 ? "square" : "sawtooth";
  const SUST = p => (p >= 40 && p < 56) || (p >= 56 && p < 80) || (p >= 88 && p < 96);   // strings, brass, reeds, pipes, pads
  class Player {
    constructor(ac, dest, lookahead) { this.look = lookahead || 0.5; this.ac = ac; this.dest = dest || ac.destination; this.timer = 0; this.nodes = new Set(); }
    play(u, onEnd) {
      this.stop();
      const { events, seconds } = parse(u), ac = this.ac;
      const master = ac.createGain(); master.gain.value = 0.22; master.connect(this.dest); this.master = master;
      const ch = Array.from({ length: 16 }, () => ({ prog: 0, vol: 100, expr: 127, pan: 64, bend: 0 }));
      const on = new Map(); let i = 0; const t0 = ac.currentTime + 0.1; this.t0 = t0; this.len = seconds;
      const noise = ac.createBuffer(1, ac.sampleRate, ac.sampleRate), nd = noise.getChannelData(0);
      for (let k = 0; k < nd.length; k++) nd[k] = Math.random() * 2 - 1;
      const note = (c, n, v, t) => {
        const C = ch[c], g = ac.createGain(), pan = ac.createStereoPanner ? ac.createStereoPanner() : null;
        const amp = (v / 127) * (C.vol / 127) * (C.expr / 127);
        if (pan) { pan.pan.value = (C.pan - 64) / 64; g.connect(pan); pan.connect(master); } else g.connect(master);
        let src;
        if (c === 9) {   // drums: filtered noise / low sine for kicks
          if (n === 35 || n === 36) { src = ac.createOscillator(); src.frequency.setValueAtTime(120, t); src.frequency.exponentialRampToValueAtTime(40, t + 0.15); }
          else { src = ac.createBufferSource(); src.buffer = noise; const f = ac.createBiquadFilter(); f.type = n >= 42 && n <= 59 ? "highpass" : "bandpass"; f.frequency.value = n >= 42 && n <= 59 ? 6000 : 1500; src.connect(f); f.connect(g); src._f = 1; }
          const dec = n >= 49 && n <= 57 ? 0.6 : 0.18;
          g.gain.setValueAtTime(amp * 1.2, t); g.gain.exponentialRampToValueAtTime(0.001, t + dec);
          if (!src._f) src.connect(g); src.start(t); src.stop(t + dec + 0.05);
          this.nodes.add(src); src.onended = () => this.nodes.delete(src);
          return null;
        }
        src = ac.createOscillator(); src.type = WAVE(C.prog);
        src.frequency.value = 440 * Math.pow(2, (n - 69 + C.bend) / 12);
        src.connect(g); const sus = SUST(C.prog);
        g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(amp, t + (sus ? 0.04 : 0.008));
        if (!sus) g.gain.setTargetAtTime(amp * 0.35, t + 0.02, 0.4);
        src.start(t); this.nodes.add(src); src.onended = () => this.nodes.delete(src);
        return { src, g, sus };
      };
      const tick = () => {
        const horizon = ac.currentTime + this.look;
        while (i < events.length && t0 + events[i].tick / 120 < horizon) {
          const e = events[i++], t = Math.max(ac.currentTime, t0 + e.tick / 120);
          if (e.meta != null) continue;
          const st = e.d[0] & 0xf0, c = e.d[0] & 15, C = ch[c];
          if (st === 0x90 && e.d[2] > 0) { const k = c * 128 + e.d[1], r = note(c, e.d[1], e.d[2], t); if (r) { const old = on.get(k); if (old) old.push(r); else on.set(k, [r]); } }
          else if (st === 0x80 || st === 0x90) {
            const k = c * 128 + e.d[1], l = on.get(k), r = l && l.shift();
            if (r) { r.g.gain.cancelScheduledValues(t); r.g.gain.setTargetAtTime(0, t, r.sus ? 0.08 : 0.05); r.src.stop(t + 0.5); }
          } else if (st === 0xc0) C.prog = e.d[1];
          else if (st === 0xb0) { if (e.d[1] === 7) C.vol = e.d[2]; else if (e.d[1] === 11) C.expr = e.d[2]; else if (e.d[1] === 10) C.pan = e.d[2]; }
          else if (st === 0xe0) C.bend = (((e.d[2] << 7) | e.d[1]) - 8192) / 4096;
        }
        if (i >= events.length && ac.currentTime > t0 + seconds + 0.6) { this.stop(); if (onEnd) onEnd(); return; }
        this.timer = setTimeout(tick, 100);
      };
      tick();
    }
    get position() { return this.master ? Math.max(0, this.ac.currentTime - this.t0) : 0; }
    stop() {
      clearTimeout(this.timer); this.timer = 0;
      for (const n of this.nodes) { try { n.onended = null; n.stop(); } catch (e) {} }
      this.nodes.clear();
      if (this.master) { try { this.master.disconnect(); } catch (e) {} this.master = null; }
    }
  }
  G.FAXMI = { parse, toMidi, Player };
})(typeof window !== "undefined" ? window : globalThis);
