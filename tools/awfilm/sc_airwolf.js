// Airwolf promo film (JKP601 v059). Egypt theater, terrain x4 (render.cjs &hgt=4), desert mountains.
// Cuts follow the music's strong onsets (hawke's arrangement of the Airwolf theme, 115.4 s; music ends 107.5 s).
(() => { const F = FILM, S = {}, K = F.K, D2R = Math.PI / 180;
const lerp = F.lerp, sm = F.smooth, vlerp = F.vlerp;
S.sky = [0.90, 0.80, 0.66];
const C0 = [958000, 512000];
const G = (x, y) => terrainH(x, y);
const GS = (x, y) => { let m = -1e9; for (const [a, b] of [[0,0],[1500,0],[-1500,0],[0,1500],[0,-1500],[1000,1000],[-1000,-1000],[1000,-1000],[-1000,1000]]) m = Math.max(m, G(x + a, y + b)); return m; };
// Catmull-Rom track: keys [t, x, y, agl]; xy relative to C0; z = smoothed ground + agl (or abs alt if key[4] === 'abs')
function track(keys){
  const cr = (p0, p1, p2, p3, k) => 0.5 * ((2 * p1) + (-p0 + p2) * k + (2 * p0 - 5 * p1 + 4 * p2 - p3) * k * k + (-p0 + 3 * p1 - 3 * p2 + p3) * k * k * k);
  const raw = t => { let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
    const a = keys[Math.max(0, i - 1)], b = keys[i], c = keys[i + 1], d = keys[Math.min(keys.length - 1, i + 2)];
    const k = Math.max(0, Math.min(1, (t - b[0]) / (c[0] - b[0])));
    return [1, 2, 3].map(j => cr(a[j], b[j], c[j], d[j], k)); };
  const o = {};
  o.xy = t => { const r = raw(t); return [C0[0] + r[0], C0[1] + r[1], r[2]]; };
  o.pos = t => { const [x, y, agl] = o.xy(t); return [x, y, (keys[0][4] === 'abs' ? 0 : GS(x, y)) + agl]; };
  o.hdg = t => { const a = o.xy(t - 0.08), b = o.xy(t + 0.08); return Math.atan2(b[0] - a[0], b[1] - a[1]) / D2R; };
  o.spd = t => { const a = o.xy(t - 0.08), b = o.xy(t + 0.08); return Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.16; };
  o.q = (t, extra = {}) => { const h = o.hdg(t), h2 = o.hdg(t + 0.4); let dh = ((h2 - h + 540) % 360) - 180;
    const roll = Math.max(-60, Math.min(60, dh * 5)) + (extra.roll || 0);
    const pitch = -Math.min(10, o.spd(t) / 120) + (extra.pitch || 0);
    return F.att(h, pitch, roll); };
  return o;
}
const local = (o, t, v) => vadd(o.pos(t), qRot(o.q(t), v));
// helicopter + its extras: shadow, dust when low, AB flames
function heli(o, t, opt = {}){
  const p = o.pos(t), q = o.q(t, opt);
  F.obj("AIRWOLF", p, q, { prop: (F.fidx % 2) * 3 });
  const g = G(p[0], p[1]), agl = p[2] - g;
  if (agl < 500 && !opt.noShadow) F.puff([p[0], p[1], g + 4], 38 * (1 + agl / 800), [0.10, 0.08, 0.06], 0.32 * (1 - agl / 500), false, true, 0.3);
  if (agl < 260 && !opt.noDust) F.emit(t, { t0: -10, rate: 18, life: 2.2, seed: 5, pos: tb => { const pp = o.pos(tb); return [pp[0], pp[1], G(pp[0], pp[1]) + 10]; },
    r0: 40, r1: 160, rise: 25, col: [0.80, 0.68, 0.50], a: 0.32 * (1 - agl / 260), jit: 120 });
  if (opt.ab){ const k = opt.ab;   // 0..1 flame length
    for (const s of [-1, 1]) for (let i = 0; i < 9; i++){ const f = i / 8, fl = 0.85 + 0.15 * Math.sin(F.fidx * 2.3 + i * 1.7 + s);
      const pp = local(o, t, [9 * s, -18 - f * 46 * k * fl, -2]);
      F.puff(pp, (3.2 - 1.8 * f) * (0.8 + 0.4 * k), f < 0.25 ? [1, 0.95, 0.85] : [1, 0.62 - 0.3 * f, 0.2 - 0.15 * f], (0.95 - 0.8 * f) * k, true, false, i * 0.37 + s); } }
}
S.setup = async () => {
  await F.load(["AIRWOLF"]);
  F.zenith = [0.36, 0.48, 0.66]; F.letterbox = 0.11;
  const V = 150 * 1.69 * K, VA = 560 * 1.69 * K;   // 150 kt cruise, 560 kt afterburner dash
  S.V = V; S.VA = VA;
  // 1 rise from behind a ridge: hover, climb out of the valley
  S.a = track([[0, 0, 0, -300], [3, 0, 40, 40], [6, 0, 200, 260], [9, 0, 900, 420], [12, 0, 2600, 380]]);
  // 2 head-on, low over the sand, over the camera
  S.b = track([[0, 0, 5200, 90], [4, 0, 3800, 80], [8, 0, 2000, 90], [12, 0, -400, 120]]);
  // 3 side tracking, long curve
  S.c = track([[0, -8000, -4000, 140], [4, -5000, -3600, 130], [8, -2000, -2800, 150], [12, 800, -1600, 170]]);
  // 4 close-up pace, gentle S
  S.d = track([[0, 4000, -9000, 220], [4, 4300, -6000, 210], [8, 4900, -3000, 230], [12, 5000, 0, 230]]);
  // 5 banking around a hill
  S.e = track([[0, -9000, 6000, 300], [3, -7400, 7800, 320], [6, -5200, 8400, 320], [9, -3100, 7700, 300], [12, -1800, 6000, 280]]);
  // 6 rear chase over ridges
  S.f = track([[0, 0, 14000, 300], [4, 400, 17000, 280], [8, -300, 20000, 300], [12, 300, 23000, 320]]);
  // 7 flyby past a low ground camera
  S.g = track([[0, -6000, 26000, 60], [4, -3000, 26300, 55], [8, 0, 26600, 60], [12, 3000, 26900, 70]]);
  // 8 high angle over the road/canyon
  S.h = track([[0, 6000, 30000, 200], [5, 7000, 33500, 200], [10, 8800, 36500, 220], [15, 11000, 39000, 230]]);
  // 9-10 turbo: lights the afterburner and runs
  S.i = track([[0, 0, 42000, 160], [2, 0, 43400, 160], [4, 0, 46000, 150], [8, 0, 56000, 140], [12, 0, 68000, 140], [16, 0, 80000, 150]]);
  // 11 weapons run
  S.j = track([[0, -10000, 60000, 220], [4, -7000, 60200, 200], [8, -4000, 60300, 200], [12, -1000, 60300, 230]]);
  S.tgt = [C0[0] + 4500, C0[1] + 60600]; S.tgt.push(G(S.tgt[0], S.tgt[1]) + 30);
  // 12 hero orbit: hover over the mountains
  S.k = { pos: t => { const x = C0[0] + 2000, y = C0[1] + 70000; return [x, y, GS(x, y) + 900 + 40 * Math.sin(t * 0.8)]; } };
  // 13 sunset: flies away toward the sun
  S.l = track([[0, 0, 80000, 500], [6, 600, 84000, 600], [12, 1500, 88000, 700]]);
};
S.world = (T, shot) => { F.propAlpha = 0.5; F.grade = shot.grade ? 'rgba(255,120,40,0.20)' : 'rgba(255,190,120,0.06)'; F.sky = shot.grade ? [0.98, 0.72, 0.48] : S.sky; F.zenith = shot.grade ? [0.45, 0.40, 0.55] : [0.36, 0.48, 0.66]; if (shot.draw) shot.draw(T); };
const tl = (main, sub) => k => ({ main, sub, a: Math.min(1, k * 6, (1 - k) * 6), pos: "bl" });
const ctr = (main, sub, a0 = 0.2, a1 = 0.9) => k => ({ main, sub, a: Math.max(0, Math.min(1, (k - a0) * 8, (a1 - k) * 8)), pos: "c" });
const cam = (eye, target, fov, up) => ({ eye, target, fov, up, near: 3 });
const hov = (o, t) => o.pos(t);
S.shots = [
  // 0.0-9.71  dawn valley; the helicopter rises from behind the ridge (title at the first strong beat 5.76)
  { dur: 9.71, t0: 0, t1: 9.71, draw: T => heli(S.a, T, { pitch: T < 4 ? 6 : 0 }),
    cam: (T, k) => { const p = S.a.pos(T); const e = [C0[0] + 420, C0[1] - 900, G(C0[0] + 420, C0[1] - 900) + 120];
      return cam(e, vadd(p, [0, 0, 30]), lerp(0.30, 0.42, k)); },
    fade: k => Math.max(0, 1 - k * 2.2), title: ctr("AIRWOLF", "Fighters Anthology  ·  JKP601", 0.55, 0.97) },
  // 9.71-16.63 head-on, low; passes over the camera
  { dur: 6.92, t0: 0, t1: 12, draw: T => heli(S.b, T),
    cam: (T, k) => { const x = C0[0], y = C0[1] + 1200, e = [x + 120, y, G(x, y) + 40]; const d = vlen(vsub(S.b.pos(T), e)); return cam(vadd(e, F.shake(T, 2)), vadd(S.b.pos(T), [0, 0, 20]), Math.max(0.12, Math.min(0.9, 420 / Math.max(1, d)))); } },
  // 16.63-22.57 side tracking
  { dur: 5.94, t0: 0, t1: 12, draw: T => heli(S.c, T),
    cam: (T, k) => { const p = S.c.pos(T), h = S.c.hdg(T); const r = F.dirOf(h + 90, 0); return cam(vadd(vadd(p, vmul(r, -520)), [0, 0, 30]), p, 0.32); } },
  // 22.57-28.51 close pace on the nose and cockpit
  { dur: 5.94, t0: 0, t1: 12, draw: T => heli(S.d, T),
    cam: (T, k) => { const o = S.d; return cam(local(o, T, [-60 + 30 * k, 95 - 40 * k, 10]), local(o, T, [0, 10, 8]), 0.75, qRot(o.q(T), [0, 0, 1])); } },
  // 28.51-36.9 banks round the hill, long lens from a hillside
  { dur: 8.39, t0: 0, t1: 12, draw: T => heli(S.e, T, { roll: 8 }),
    cam: (T, k) => { const x = C0[0] - 4800, y = C0[1] + 3600, e = [x, y, G(x, y) + 380]; const d = vlen(vsub(S.e.pos(T), e)); return cam(e, S.e.pos(T), Math.max(0.06, 380 / d)); } },
  // 36.9-43.82 rear chase over the ridges
  { dur: 6.92, t0: 0, t1: 12, draw: T => heli(S.f, T),
    cam: (T, k) => { const o = S.f, p = o.pos(T), h = o.hdg(T), b = F.dirOf(h, 0); return cam(vadd(vadd(p, vmul(b, -260 + 60 * k)), [0, 0, 70 - 30 * k]), vadd(p, vmul(b, 200)), 0.7); } },
  // 43.82-51.73 low flyby past the camera, whip pan
  { dur: 7.91, t0: 0, t1: 12, draw: T => heli(S.g, T),
    cam: (T, k) => { const x = C0[0] - 200, y = C0[1] + 26420, e = [x, y, G(x, y) + 25]; const d = vlen(vsub(S.g.pos(T), e)); return cam(vadd(e, F.shake(T * 1.5, 3)), vadd(S.g.pos(T), [0, 0, 15]), Math.max(0.1, Math.min(1.0, 330 / d))); } },
  // 51.73-61.6 high angle following over the canyon road, shadow on the sand
  { dur: 9.87, t0: 0, t1: 15, draw: T => heli(S.h, T),
    cam: (T, k) => { const o = S.h, p = o.pos(T), h = o.hdg(T), b = F.dirOf(h, 0); return cam(vadd(vadd(p, vmul(b, -330)), [160, 0, 420 - 120 * k]), vadd(p, vmul(b, 60)), 0.6); } },
  // 61.6-68.52 TURBO: afterburner lights, the helicopter surges away
  { dur: 6.92, t0: 0, t1: 6.92, draw: T => heli(S.i, T, { ab: sm((T - 1.4) / 0.8), pitch: T > 1.4 && T < 3 ? -6 : 0 }),
    cam: (T, k) => { const o = S.i; const p = o.pos(Math.min(T, 2.2)); const e = local({ pos: () => p, q: () => o.q(2.2) }, 0, [-110, -150, 18]);
      const d = vlen(vsub(o.pos(T), e)); return cam(T < 2.2 ? local(o, T, [-110, -150, 18]) : vadd(e, F.shake(T * 3, 4 * (1 - k))), o.pos(T), T < 2.2 ? 0.7 : Math.max(0.08, Math.min(0.7, 160 / d))); },
    title: tl("TURBO", "560 kt with the afterburner") },
  // 68.52-76.44 afterburner dash, low, chase plane alongside
  { dur: 7.92, t0: 7, t1: 14.9, draw: T => heli(S.i, T, { ab: 1 }),
    cam: (T, k) => { const o = S.i, p = o.pos(T), h = o.hdg(T), r = F.dirOf(h + 90, 0), b = F.dirOf(h, 0); return cam(vadd(vadd(vadd(p, vmul(r, 180 - 60 * k)), vmul(b, -120 + 200 * k)), [0, 0, 25]), p, 0.62); } },
  // 76.44-87.31 weapons: chain guns, then a missile into the target on the hillside
  { dur: 10.87, t0: 0, t1: 10.87, draw: T => { const o = S.j; heli(o, T);
      for (const s of [-1, 1]) F.guns(T, 2.2, 4.4, t => local(o, t, [23 * s, 8, -3]), t => vsub(S.tgt, local(o, t, [23 * s, 8, -3])), { rate: 20, flash: 6 });
      const tl0 = 5.6, mp = t => { const a = local(o, tl0, [-18, 0, -6]), k2 = Math.min(1, (t - tl0) / 1.6); return vlerp(a, S.tgt, k2 * k2 * (1.2 - 0.2 * k2)); };
      if (T > tl0 && T < tl0 + 1.6){ F.puff(mp(T), 9, [1, 0.9, 0.6], 1, true); }
      if (T > tl0) F.trail(T, tl0, mp, { t1: tl0 + 1.6, rate: 60, life: 3, r0: 6, r1: 40, col: [0.85, 0.83, 0.8], a: 0.5 });
      F.blast(T, tl0 + 1.6, () => S.tgt, 220, { debris: true });
      if (T > 2.2) F.emit(T, { t0: 2.4, t1: 4.6, rate: 30, life: 1.5, seed: 4, pos: (tb, i, r) => vadd(S.tgt, [(r - 0.5) * 300, ((r * 7.1) % 1 - 0.5) * 300, 0]), r0: 20, r1: 70, rise: 30, col: [0.75, 0.63, 0.47], a: 0.6 }); },
    cam: (T, k) => { const o = S.j; if (T < 5.2) return cam(local(o, T, [110, -260, 110]), vadd(local(o, T, [0, 120, 0]), [0, 0, -20]), 0.62);
      const e = [S.tgt[0] - 2600, S.tgt[1] - 1500, S.tgt[2] + 350]; return cam(e, vlerp(o.pos(T), S.tgt, sm((T - 5.4) / 1.6)), 0.34); } },
  // 87.31-97.18 hero orbit around the hovering helicopter
  { dur: 9.87, t0: 0, t1: 9.87, draw: T => { const p = S.k.pos(T); F.obj("AIRWOLF", p, F.att(20 + 4 * Math.sin(T * 0.5), 2, 2 * Math.sin(T * 0.7)), { prop: F.fidx }); },
    cam: (T, k) => { const p = S.k.pos(T), a = (200 + 230 * sm(k)) * D2R; return cam(vadd(p, [Math.sin(a) * 200, Math.cos(a) * 200, 40 - 50 * k]), vadd(p, [0, 0, 5]), 0.75); } },
  // 97.18-107.5 sunset: away toward the sun, title
  { dur: 10.32, t0: 0, t1: 12, draw: T => heli(S.l, T),
    cam: (T, k) => { const o = S.l, p = o.pos(T); const e = vadd(o.pos(0), [-120, -420, 90]); const d = vlen(vsub(p, e)); return cam(e, vadd(p, [0, 0, 30]), Math.max(0.1, Math.min(0.8, 300 / d))); },
    title: ctr("AIRWOLF", "Fighters Anthology  ·  hawke", 0.35, 0.98), grade: true },
  // 107.5-115.38 end card
  { dur: 7.88, t0: 12, t1: 12, draw: T => heli(S.l, T),
    cam: (T, k) => { const o = S.l; return cam(vadd(o.pos(0), [-120, -420, 90]), vadd(o.pos(12), [0, 0, 30]), 0.1); },
    card: k => ({ main: "AIRWOLF", sub: "Fighters Anthology  ·  JKP601 v059", sub2: "fashion-hawke.vercel.app/tools/airwolf.html   ·   Music: Airwolf Theme (Sylvester Levay), arranged by hawke", a: Math.min(1, k * 3, (1 - k) * 4 + 0.2), bg: Math.min(1, k * 2) }) },
];
F.scenes.airwolf = S; })();
