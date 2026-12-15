// Top Gun Maverick homage: one F-14A against two Su-57s over snowy mountains (VLA theater, FA shapes F14 / SU57A / AA11B / SIDE).
// One continuous choreography in world time T (s); the shots below pick windows of it (some in slow motion).
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp, sm = F.smooth, lerp = F.lerp;
const V = 2300;                         // F-14 cruise, units/s (~450 kt)
S.sky = [0.80, 0.84, 0.90];
// lag program: piecewise keys [{t, L, off:[x,y,z]}] eased
const keyed = keys => t => { let i = 0; while (i < keys.length - 1 && t > keys[i + 1].t) i++;
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], k = b.t > a.t ? sm((t - a.t) / (b.t - a.t)) : 0;
  return { L: lerp(a.L, b.L, k), off: vlerp(a.off, b.off, k) }; };
// homing missile: precomputed pure pursuit with lead, speed ramp and turn-rate limit
const missile = (p0, v0, t0, tgt, opt = {}) => { const dt = 1 / 120, N = Math.round((opt.dur || 4) / dt), P = [], Q = [];
  let p = p0.slice(), d = vnorm(v0), s = vlen(v0), tEnd = null;
  for (let i = 0; i <= N; i++){ const t = t0 + i * dt; P.push(p.slice()); Q.push(d.slice());
    if (tEnd != null) continue;
    const g = tgt(t), want = vnorm(vsub(vadd(g, vmul(opt.tv ? opt.tv(t) : [0, 0, 0], 0.15)), p)), age = i * dt;
    const turn = age < (opt.coast || 0.25) ? 0 : (opt.rate || 50) * Math.PI / 180 * dt, cosA = clamp(vdot(d, want), -1, 1), ang = Math.acos(cosA);
    if (ang > 1e-5){ const k = Math.min(1, turn / ang); d = vnorm(vadd(vmul(d, 1 - k), vmul(want, k))); }
    s = Math.min(opt.vmax || 7000, s + (opt.acc || 4000) * dt); p = vadd(p, vmul(d, s * dt));
    if (vlen(vsub(g, p)) < (opt.hitR || 150) || (opt.tForce && t >= opt.tForce)) tEnd = t; }
  const at = t => clamp(Math.round((t - t0) / dt), 0, N);
  return { t0, tEnd: tEnd ?? t0 + N * dt, pos: t => P[at(Math.min(t, tEnd ?? 1e9))], dir: t => Q[at(Math.min(t, tEnd ?? 1e9))],
    q: t => { const v = Q[at(t)]; return F.att(Math.atan2(v[0], v[1]) * 180 / Math.PI, Math.asin(clamp(v[2], -1, 1)) * 180 / Math.PI, 0); } };
};
S.setup = async () => {
  await F.load(["F14", "SU57A", "AA11B", "SIDE"]);
  F.zenith = [0.30, 0.45, 0.70]; F.deep = [0.06, 0.14, 0.22]; F.fog = [30000, 170000]; F.HM = 2.0;
  F.snowLine = 5000; F.snow = [0.94, 0.96, 1.0]; F.rock = [0.42, 0.42, 0.46]; F.sunCol = [1, 0.88, 0.70];
  const sd = vnorm([0.75, 0.25, 0.32]); SUN[0] = sd[0]; SUN[1] = sd[1]; SUN[2] = sd[2];
  const S0 = S.start || [172.5 * 8192 - 100000, 154.5 * 8192 + 55000];
  const keys = [
    { t: -16, hdg: 100, pitch: 0, roll: 0, spd: V }, { t: -10, hdg: 100, pitch: 0, roll: 0, spd: V }, { t: -7.5, hdg: 86, pitch: 0, roll: -45, spd: V }, { t: -5, hdg: 84, pitch: 0, roll: 0, spd: V },
    { t: -2, hdg: 112, pitch: 0, roll: 55, spd: V }, { t: 0.5, hdg: 112, pitch: 0, roll: 0, spd: V }, { t: 3, hdg: 95, pitch: 0, roll: -40, spd: V },
    { t: 5, hdg: 95, pitch: 0, roll: 0, spd: V }, { t: 6.6, hdg: 95, pitch: 0, roll: 0, spd: V },
    { t: 7.6, hdg: 72, pitch: 14, roll: -82, spd: V }, { t: 9.2, hdg: 45, pitch: 36, roll: -60, spd: V * 0.95 }, { t: 11, hdg: 22, pitch: 34, roll: -30, spd: V * 0.92 },
    { t: 13, hdg: 0, pitch: 22, roll: -78, spd: V * 0.9 }, { t: 15, hdg: 300, pitch: 10, roll: -82, spd: V * 0.88 }, { t: 16.5, hdg: 282, pitch: 1, roll: -12, spd: V * 0.9 },
    { t: 19, hdg: 276, pitch: 0, roll: 0, spd: V * 0.9 }, { t: 21, hdg: 252, pitch: -5, roll: -55, spd: V * 0.95 }, { t: 23, hdg: 216, pitch: -8, roll: -72, spd: V },
    { t: 24.6, hdg: 202, pitch: -2, roll: -15, spd: V * 0.9 }, { t: 26.2, hdg: 198, pitch: 14, roll: 0, spd: V * 0.5 }, { t: 27.6, hdg: 196, pitch: 4, roll: 0, spd: V * 0.48 },
    { t: 29.2, hdg: 195, pitch: 0, roll: 0, spd: V * 0.68 }, { t: 32.5, hdg: 178, pitch: 2, roll: 25, spd: V * 0.85 }, { t: 36, hdg: 160, pitch: 8, roll: 0, spd: V },
    { t: 44, hdg: 150, pitch: 14, roll: 0, spd: V }];
  const z0 = S.z0 || 9000;
  const f14 = S.f14 = F.program(keys, [S0[0], S0[1], z0], { tail: 10 });
  // angle of attack shown on the drawn F-14 (nose above the flight path) and wing sweep
  S.alpha = T => 3 + 16 * sm((T - 25.2) / 0.9) * (1 - sm((T - 27.8) / 1.2)) + 6 * sm((T - 7.0) / 0.5) * (1 - sm((T - 9.5) / 1)) + 6 * sm((T - 12.6) / 0.6) * (1 - sm((T - 16) / 0.8));
  S.sweep = T => { const v = f14.at(T).spd; return clamp(Math.round((20 + (v - 0.5 * V) / (0.45 * V) * 48) / 4) * 4, 20, 68); };
  S.f14q = T => { const a = f14.at(T); return F.att(a.hdg, a.pitch + S.alpha(T), a.roll); };
  // Su-57s ride the F-14's own path, lagging L seconds (negative = ahead), offset in its frame
  const follower = lk => { const pos = t => { const k = lk(t), tt = t - k.L; return vadd(f14.pos(tt), qRot(f14.q(tt), k.off)); }; return { pos, lk }; };
  S.TK1 = 18.4; S.TK2 = 29.6;
  S.s1 = follower(keyed([{ t: -20, L: 2.3, off: [-260, 0, 140] }, { t: 6, L: 2.1, off: [-200, 0, 120] }, { t: 12.2, L: 2.0, off: [-150, 0, 60] },
    { t: 14.0, L: 0.7, off: [150, 0, 420] }, { t: 15.6, L: -0.45, off: [90, 0, 90] }, { t: 17, L: -0.42, off: [40, 0, 60] }, { t: 30, L: -0.42, off: [40, 0, 60] }]));
  S.s2 = follower(keyed([{ t: -20, L: 3.3, off: [320, 0, 260] }, { t: 8, L: 3.1, off: [300, 0, 200] }, { t: 20, L: 1.0, off: [120, 0, 120] }, { t: 24.4, L: 0.8, off: [60, 0, 80] },
    { t: 26.2, L: 0.3, off: [0, 0, 380] }, { t: 27.6, L: -0.75, off: [-40, 0, 140] }, { t: 40, L: -0.75, off: [-40, 0, 140] }]));
  for (const s of [S.s1, S.s2]) s.q = T => F.pathQ(s.pos, T, null);
  // wrecks: after the kill the Su-57 keeps its velocity, falls and tumbles
  const wreck = (s, tk) => { const p0 = s.pos(tk), v0 = vmul(vsub(s.pos(tk + 0.02), s.pos(tk - 0.02)), 25);
    const pos = T => { const u = Math.max(0, T - tk), e = (1 - Math.exp(-0.5 * u)) / 0.5; return [p0[0] + v0[0] * e, p0[1] + v0[1] * e, p0[2] + v0[2] * e - 0.5 * F.G * u * u]; };
    let tg = tk; while (tg < tk + 30 && pos(tg)[2] > F.terrH(pos(tg)[0], pos(tg)[1])) tg += 0.02;
    return { pos, tg, q: T => { const b = F.pathQ(pos, T, 0); return qMul(b, qAxis([0, 1, 0], (T - tk) * 4.2)); } }; };
  S.w1 = wreck(S.s1, S.TK1); S.w2 = wreck(S.s2, S.TK2);
  // R-73 from Su-57 #1, decoyed by the flares
  S.TM = 4.6; S.TF = [6.45, 6.6, 6.75, 6.9, 7.05, 7.2, 7.35, 7.5];
  S.flares = []; for (const tf of S.TF) for (const sd of [-1, 1]){ const p0 = vadd(f14.pos(tf), qRot(f14.q(tf), [sd * 30, -90, -15])), v0 = vadd(vmul(f14.vel(tf), 0.8), qRot(f14.q(tf), [sd * 700, -150, -350]));
    S.flares.push({ tf, pos: T => { const u = Math.max(0, T - tf), e = (1 - Math.exp(-1.3 * u)) / 1.3; return [p0[0] + v0[0] * e, p0[1] + v0[1] * e, p0[2] + v0[2] * e - 0.25 * F.G * u * u]; } }); }
  const fl = S.flares[6];
  const m1p0 = vadd(S.s1.pos(S.TM), qRot(S.s1.q(S.TM), [0, 20, -45]));
  S.m1 = missile(m1p0, vsub(S.s1.pos(S.TM + 0.01), S.s1.pos(S.TM)).map(x => x * 100), S.TM, t => t < 6.7 ? vadd(f14.pos(t), vmul(f14.vel(t), 0.4)) : fl.pos(t), { rate: 60, dur: 4, acc: 2200, vmax: 4400, hitR: 120 });
  // AIM-9 from the F-14 at #2
  S.TA = 28.2;
  const a9p0 = vadd(f14.pos(S.TA), qRot(S.f14q(S.TA), [-70, 20, -22]));
  S.m2 = missile(a9p0, f14.vel(S.TA), S.TA, t => S.s2.pos(t), { rate: 45, dur: 3, acc: 1700, vmax: 5000, hitR: 90, coast: 0.2 });
  S.TK2 = S.m2.tEnd; S.w2 = wreck(S.s2, S.TK2);
  // terrain: canyon along the path for the low-level chase, then a wide corridor under the dogfight
  const pts = []; for (let t = -16; t <= 46; t += 0.25){ const p = f14.pos(t), low = t < 7.4; pts.push([p[0], p[1], low ? p[2] - 380 : Math.min(p[2], f14.pos(Math.max(7.4, t - 3))[2]) - 2800, low ? 900 : 2200]); }
  F.canyon = { pts: pts.map(q => [q[0], q[1], q[2]]), W: 1100, slope: 0.85, reach: 26000, Ws: pts.map(q => q[3]) };
  // path bbox -> detail mesh
  let lo = [1e9, 1e9], hi = [-1e9, -1e9]; for (const q of pts){ lo = [Math.min(lo[0], q[0]), Math.min(lo[1], q[1])]; hi = [Math.max(hi[0], q[0]), Math.max(hi[1], q[1])]; }
  S.c = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]; const R = Math.max(hi[0] - lo[0], hi[1] - lo[1]) / 2 + 22000;
  if (!S.noMesh){ F.buildDetail(S.c[0], S.c[1], R, Math.max(380, R / 170)); F.buildDetail(S.c[0], S.c[1], 320000, 3200); }
  S.R = R;
};
// afterburner glow (additive) behind each nozzle
const glow = (pos, q, xs, y, z, a) => { for (const x of xs){ const p = vadd(pos, qRot(q, [x, y, z])); F.puff(p, 16, [1, 0.6, 0.25], 0.55 * a, true); F.puff(vadd(p, qRot(q, [0, -25, 0])), 11, [1, 0.85, 0.55], 0.5 * a, true); } };
const vapor = (T, posF, qF, xs, t0, t1, seed) => { for (const x of xs) F.emit(T, { t0, t1, rate: 160, life: 0.8, seed: seed + x, pos: tb => vadd(posF(tb), qRot(qF(tb), [x, -10, 0])), r0: 9, r1: 26, col: [1, 1, 1], a: 0.3 }); };
S.world = (T, shot) => {
  const f14 = S.f14, fp = f14.pos(T), fq = S.f14q(T), fi = F.fidx;
  F.obj("F14", fp, fq, { st: { ab: true, abf: fi % 3, sweep: S.sweep(T), brake: T > 25 && T < 28.2 } });
  glow(fp, fq, [-22, 22], -112, -4, T > 25 && T < 28 ? 0.4 : 1);
  vapor(T, f14.pos, S.f14q, [-62, 62], 7.2, 9.8, 1); vapor(T, f14.pos, S.f14q, [-62, 62], 12.6, 16, 2); vapor(T, f14.pos, S.f14q, [-62, 62], 21.5, 24.4, 3);
  // Su-57s
  for (const [s, tk, w] of [[S.s1, S.TK1, S.w1], [S.s2, S.TK2, S.w2]]){
    if (T < tk){ const p = s.pos(T), q = s.q(T); F.obj("SU57A", p, q, { st: { ab: true, abf: (fi + 1) % 3 } }); glow(p, q, [-20, 20], -110, 0, 0.8); }
    else if (T < w.tg){ const p = w.pos(T); F.obj("SU57A", p, w.q(T), { tint: [0.05, 0.04, 0.03, 0.55] });
      F.trail(T, tk, t => w.pos(Math.min(t, w.tg)), { t1: w.tg, rate: 40, life: 5, r0: 30, r1: 170, fire: true, seed: tk }); }
    F.blast(T, tk, () => s.pos(tk), 260, { debris: true });
    if (T > w.tg) { F.blast(T, w.tg, () => w.pos(w.tg), 520); F.emit(T, { t0: w.tg, rate: 12, life: 9, seed: 5 + tk, pos: () => w.pos(w.tg), r0: 160, r1: 700, rise: 220, col: [0.1, 0.09, 0.08], a: 0.7 }); }
  }
  // R-73: smoke trail, flies into the flares and bursts
  const m1 = S.m1; if (T > m1.t0 && T < m1.tEnd){ F.obj("AA11B", m1.pos(T), m1.q(T), { scale: 1.3 }); F.puff(vsub(m1.pos(T), vmul(m1.dir(T), 40)), 26, [1, 0.8, 0.5], 0.9, true); }
  if (T > m1.t0) F.trail(T, m1.t0, t => vsub(m1.pos(Math.min(t, m1.tEnd)), vmul(m1.dir(t), 50)), { t1: m1.tEnd, rate: 60, life: 3.2, r0: 10, r1: 70, col: [0.88, 0.88, 0.9], a: 0.55, rise: 0, seed: 11 });
  F.blast(T, m1.tEnd, () => m1.pos(m1.tEnd), 200, { debris: true });
  // flares: blinding magnesium balls with white smoke
  for (const f of S.flares) if (T > f.tf && T < f.tf + 3.2){ const k = (T - f.tf) / 3.2; F.puff(f.pos(T), 38 * (1 - 0.5 * k), [1, 0.92, 0.75], 0.95 * (1 - k * k), true); F.puff(f.pos(T), 90 * (1 - 0.4 * k), [1, 0.6, 0.25], 0.35 * (1 - k), true);
    F.emit(T, { t0: f.tf, t1: f.tf + 3.2, rate: 70, life: 2.2, seed: f.tf * 7, pos: tb => f.pos(tb), r0: 26, r1: 80, col: [0.92, 0.92, 0.94], a: 0.4, rise: 20 }); }
  // F-14 gun burst on #1
  const gun = t => vadd(f14.pos(t), qRot(S.f14q(t), [-24, 75, 8]));
  F.guns(T, 16.9, 18.3, gun, t => vsub(vadd(S.s1.pos(t + 0.15), [0, 0, Math.sin(t * 9) * 25]), gun(t)), { rate: 40, v: 3300 * K, life: 0.45, flash: 14, col: [1, 0.85, 0.45] });
  if (T > 17.5 && T < S.TK1) for (let i = 0; i < 3; i++){ const h = Math.sin((Math.floor(T * 30) + i) * 77.7) * 43758.5, r = h - Math.floor(h); F.puff(vadd(S.s1.pos(T), qRot(S.s1.q(T), [(r - 0.5) * 120, (r * 3 % 1 - 0.5) * 140, 10])), 14, [1, 0.8, 0.4], 0.9, true); }
  // #2 shoots at the F-14 and misses
  const gun2 = t => vadd(S.s2.pos(t), qRot(S.s2.q(t), [22, 80, 10]));
  F.guns(T, 21.6, 22.9, gun2, t => vsub(vadd(f14.pos(t + 0.2), qRot(S.f14q(t), [120 + 60 * Math.sin(t * 5), 200, 90])), gun2(t)), { rate: 30, v: 3300 * K, life: 0.5, flash: 12, col: [1, 0.55, 0.35] });
  // AIM-9
  const m2 = S.m2; if (T > m2.t0 && T < m2.tEnd){ F.obj("SIDE", m2.pos(T), m2.q(T), { scale: 1.2 }); F.puff(vsub(m2.pos(T), vmul(m2.dir(T), 35)), 24, [1, 0.8, 0.5], 0.9, true); }
  else if (T <= m2.t0) F.obj("SIDE", vadd(f14.pos(T), qRot(fq, [-70, 20, -22])), fq, { scale: 1.2 });
  if (T > m2.t0) F.trail(T, m2.t0, t => vsub(m2.pos(Math.min(t, m2.tEnd)), vmul(m2.dir(t), 40)), { t1: m2.tEnd, rate: 60, life: 3.5, r0: 9, r1: 65, col: [0.9, 0.9, 0.92], a: 0.55, seed: 21 });
  // low cloud banks clinging to the peaks
  F.clouds(S.c, 34, S.R * 1.8, 14500, 3000, 41, [0.97, 0.98, 1.0], 0.7);
};
// ---------- cameras ----------
const sh = F.shake;
const fx = (p, q, l) => vadd(p, qRot(q, l));
const C = {
  // locked off camera on a fixed world point, following a target
  fixed: (eye, tgtF, fov) => (T, k) => ({ eye, target: tgtF(T), fov }),
};
S.cams = {
  vista: (T, k) => { const p = S.f14.pos(T), b = vadd(S.f14.pos(-5.5), [-2500 + 3000 * k, 5200, 0]); const e = [b[0], b[1], Math.max(F.terrN(b[0], b[1]), S.f14.pos(-5.5)[2]) + 2600 - 600 * k]; return { eye: e, target: vadd(p, [0, 0, 200]), fov: 0.62 }; },
  side: (T, k) => { const p = S.f14.pos(T), q = S.f14.q(T); return { eye: vadd(fx(p, q, [240 - 60 * k, 60 + 140 * k, 40]), sh(T * 2, 3)), target: fx(p, q, [0, 40, 0]), up: [0, 0, 1], fov: 0.75, near: 4 }; },
  reveal: (T, k) => { const a = S.f14.pos(3.6); const e = vadd(a, [300, 1500, 900]); return { eye: vadd(e, sh(T, 2)), target: vlerp(S.s1.pos(T), S.s2.pos(T), 0.4), fov: 0.32 - 0.08 * k }; },
  su57close: (T, k) => { const p = S.s1.pos(T), q = S.s1.q(T); return { eye: vadd(fx(p, q, [-150 + 120 * k, 190 - 40 * k, 50]), sh(T * 3, 1.5)), target: fx(p, q, [0, 30 * k, 0]), up: qRot(q, [0, 0, 1]), fov: 0.7, near: 4 }; },
  launch: (T, k) => { const p = S.s1.pos(T), q = S.s1.q(T); return { eye: vadd(fx(p, q, [95, -230, 70]), sh(T * 4, T > S.TM ? 4 : 1)), target: vlerp(fx(p, q, [0, 800, 0]), S.f14.pos(T), 0.35), up: qRot(q, [0, 0, 1]), fov: 0.85, near: 4 }; },
  flares: (T, k) => { const p = S.f14.pos(T), q = S.f14.q(T); return { eye: vadd(fx(p, q, [-200 + 90 * k, -250, 70 - 40 * k]), sh(T * 4, 3)), target: fx(p, q, [0, -60, -20]), up: vlerp([0, 0, 1], qRot(q, [0, 0, 1]), 0.5), fov: 0.9, near: 4 }; },
  decoy: (T, k) => { const b = S.flares[6].pos(S.m1.tEnd); const e = vadd(b, [2600, 2200, 500]); return { eye: vadd(e, sh(T, T > S.m1.tEnd ? 18 * Math.max(0, 1 - (T - S.m1.tEnd)) + 2 : 2)), target: vlerp(S.m1.pos(T), b, 0.5), fov: 0.42 }; },
  pullup: (T, k) => { const p0 = S.f14.pos(8.6), e = vadd(p0, [-150, 300, -140]); return { eye: vadd(e, sh(T * 2, 6 * Math.exp(-Math.abs(T - 8.4) * 2) + 1)), target: S.f14.pos(T), fov: 0.8 }; },
  wideBreak: (T, k) => { const p = S.f14.pos(T); const e = vadd(p, [1900 - 900 * k, -1500 + 600 * k, 500]); return { eye: e, target: vlerp(p, S.s1.pos(T), 0.35), fov: 0.62 }; },
  overshoot: (T, k) => { const p = S.f14.pos(T), q = S.f14q(T); return { eye: vadd(fx(p, q, [-28, -30, 42]), sh(T * 3, 1.2)), target: vlerp(fx(p, q, [0, 300, 200]), S.s1.pos(T), 0.85), up: qRot(q, [0, 0, 1]), fov: 1.0, near: 3 }; },
  guns: (T, k) => { const p = S.f14.pos(T), q = S.f14q(T); return { eye: vadd(fx(p, q, [34, -150, 48]), sh(T * 5, T > 16.9 && T < 18.3 ? 3 : 1)), target: vlerp(fx(p, q, [0, 900, 0]), S.s1.pos(T), 0.6), up: qRot(q, [0, 0, 1]), fov: 0.62, near: 4 }; },
  boom: (T, k) => { const b = S.s1.pos(S.TK1), e = vadd(b, qRot(S.s1.q(S.TK1), [650, 1300, 220])); return { eye: vadd(e, sh(T * 2, 22 * Math.max(0, 1 - Math.abs(T - S.TK1) * 1.5) + 2)), target: vlerp(b, S.w1.pos(T), 0.6), fov: 0.6 }; },
  six: (T, k) => { const p = S.f14.pos(T), q = S.f14q(T); return { eye: vadd(fx(p, q, [45, 170, 62]), sh(T * 3, 2)), target: vlerp(fx(p, q, [0, -300, 20]), S.s2.pos(T), 0.75), up: qRot(q, [0, 0, 1]), fov: 0.5, near: 4 }; },
  brake: (T, k) => { const p = S.f14.pos(T), q = S.f14.q(T); return { eye: vadd(fx(p, q, [1150 - 200 * k, 100 + 300 * k, 120]), sh(T, 2)), target: vlerp(p, S.s2.pos(T), 0.35), up: [0, 0, 1], fov: 0.6 }; },
  fox2: (T, k) => { const p = S.f14.pos(T), q = S.f14q(T); return { eye: vadd(fx(p, q, [-120, -190, 38]), sh(T * 4, T > S.TA ? 3 : 1)), target: fx(p, q, [-40, 420, 0]), up: qRot(q, [0, 0, 1]), fov: 0.8, near: 4 }; },
  kill2: (T, k) => { const b = S.s2.pos(S.TK2), e = vadd(b, [-2600, -1500, 500]); return { eye: vadd(e, sh(T * 2, 20 * Math.max(0, 1 - Math.abs(T - S.TK2) * 1.4) + 1.5)), target: T < S.TK2 ? vlerp(S.m2.pos(T), S.s2.pos(T), 0.5) : vlerp(b, S.w2.pos(T), 0.5), fov: 0.42 }; },
  through: (T, k) => { const p = S.f14.pos(T), q = S.f14q(T); return { eye: vadd(fx(p, q, [180 - 80 * k, 280 - 120 * k, 50]), sh(T * 2, 2)), target: fx(p, q, [0, -20, 0]), up: vlerp([0, 0, 1], qRot(q, [0, 0, 1]), 0.7), fov: 0.65, near: 4 }; },
  finale: (T, k) => { const p = S.f14.pos(T), e = vadd(p, [-700 - 900 * k, -900 - 1400 * k, -120 + 500 * k]); return { eye: e, target: vadd(p, [0, 0, 60]), fov: 0.55 }; },
};
const sl = (dur, t0, t1, cam, more) => Object.assign({ dur, t0, t1, cam: S.cams[cam] }, more || {});
const tt = (main, sub) => k => ({ main, sub, a: Math.min(1, k * 4, (1 - k) * 4) });
S.allShots = {
  title: { dur: 2.0, t0: 0, t1: 0, cam: () => ({ eye: [0, 0, 90000], target: [0, 100, 90000], fov: 1 }), card: k => ({ main: "Fighters Anthology : Top Gun Maverick", a: Math.min(1, k * 4, (1 - k) * 5), size: 0.068 }) },
  vista: sl(5.0, -8, -3, "vista", { title: tt("ONE F-14A TOMCAT", "Low level through the frozen mountains.") }),
  side: sl(4.0, -3, 1.5, "side"),
  reveal: sl(3.0, 0.8, 3.2, "reveal", { title: tt("TWO Su-57 FELONS", "Closing from six o'clock.") }),
  su57close: sl(3.0, 3.0, 4.2, "su57close"),
  launch: sl(2.5, 4.25, 5.7, "launch"),
  flares: sl(3.0, 6.0, 7.4, "flares"),
  decoy: sl(2.2, 7.1, 8.4, "decoy"),
  pullup: sl(2.6, 7.6, 10.4, "pullup"),
  wideBreak: sl(4.0, 11.0, 15.0, "wideBreak"),
  overshoot: sl(2.5, 14.0, 15.6, "overshoot"),
  guns: sl(3.0, 16.2, 18.4, "guns"),
  boom: sl(3.0, 18.2, 20.6, "boom"),
  six: sl(3.5, 20.2, 23.4, "six"),
  brake: sl(3.5, 24.6, 28.0, "brake"),
  fox2: sl(2.2, 27.8, 28.9, "fox2"),
  kill2: sl(3.2, 28.8, 31.6, "kill2"),
  through: sl(4.0, 31.0, 35.0, "through"),
  finale: sl(6.3, 35.5, 43.0, "finale", { fade: k => sm((k - 0.6) / 0.4), title: k => k > 0.7 ? { main: "Fighters Anthology", sub: "Top Gun Maverick", a: Math.min(1, (k - 0.7) * 6), pos: "c" } : null }),
};
S.order = (window.TGM_SHOTS || "title vista side reveal su57close launch flares decoy pullup wideBreak overshoot guns boom six brake fox2 kill2 through finale").split(" ");
S.shots = S.order.map(n => S.allShots[n]);
F.scenes.tgm = S; })();
