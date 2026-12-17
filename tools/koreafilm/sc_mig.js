// The MiG-15 arrives (Nov 1950); Black Thursday, 23 Oct 1951: MiGs tear into the B-29s
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.66, 0.74, 0.86];
S.setup = async () => {
  await F.load(["B29", "MIG15"]);
  F.setSun(0.4, -0.6, 0.6); F.zenith = [0.12, 0.24, 0.52];
  const Z = F.ft(25000), V = F.kt(250); S.V = V; S.Z = Z;
  const s = F.field(1); S.c0 = [s.x - 20000, s.y - 90000, Z];            // south of Sunan, heading north
  S.box = []; for (let i = 0; i < 9; i++){ const row = Math.floor(i / 3), col = i % 3 - 1; S.box.push([col * 620 + row * 120, -row * 820 - Math.abs(col) * 380, -row * 180 + col * 110]); }
  S.b = i => T => vadd(S.c0, [S.box[i][0], V * T + S.box[i][1], S.box[i][2] + Math.sin(T * 0.7 + i) * 14]);
  S.q0 = F.att(0, 0, 0);
  // four MiGs: high above, roll over and dive head-on/through the box from the north, firing
  const VM = F.kt(560);
  S.mig = [0, 1, 2, 3].map(i => T => { const s = T - 2.0, o = [(i - 1.5) * 380, 0, i * 60];
    if (s < 0) return vadd(S.c0, [o[0] + 300, V * T + 9000 + o[1] - s * 400, 4200 + o[2]]);
    const y = V * T + 9000 - VM * s * 0.9, z = Z + 4200 + o[2] - Math.min(s, 3.5) * VM * 0.42 - Math.max(0, s - 3.5) * VM * 0.25;
    return vadd(S.c0, [o[0] + 300 + s * 60 * (i - 1.5), y, z - Z]).map((v, j) => j === 2 ? z : v); });
  S.hit = 4;     // bomber that gets hit
};
S.world = (T) => {
  for (let i = 0; i < 9; i++){ const p = S.b(i), dead = i === S.hit && T > 5.4, rr = dead ? Math.min(35, (T - 5.4) * 12) : Math.sin(T * 0.6 + i) * 2;
    const pp = dead ? (t => vadd(p(t), [Math.max(0, t - 5.4) ** 2 * 18, 0, -(Math.max(0, t - 5.4) ** 2) * 45])) : p;
    F.obj("B29", pp(T), qMul(S.q0, F.att(0, dead ? -Math.min(14, (T - 5.4) * 5) : 0, rr)), { prop: F.fidx + i });
    for (const x of [-270, -120, 120, 270]) F.contrail(T, -12, pp, () => S.q0, { off: [x, -60, 10], rate: 5, life: 7, r0: 30, r1: 160, a: 0.28, seed: i * 4 + x });
    // gunners fire back (tracers from the tail and top turrets at the nearest MiG)
    if (T > 3.6 && T < 6.6 && i % 2 === 0) F.guns(T, 3.6 + i * 0.07, 6.4, t => vadd(pp(t), [0, -120, 40]), t => vsub(S.mig[i % 4](t + 0.3), pp(t)), { rate: 12, flash: 8, col: [1, 0.55, 0.3], life: 0.9 }); }
  // the hit bomber: fire from the inboard engine
  F.trail(T, 5.2, t => vadd(S.b(S.hit)(t), [Math.max(0, t - 5.4) ** 2 * 18 - 120, -40, -(Math.max(0, t - 5.4) ** 2) * 45]), { rate: 35, life: 3, r0: 16, r1: 110, fire: true });
  F.blast(T, 5.2, () => vadd(S.b(S.hit)(5.2), [-120, -30, 0]), 70);
  for (let i = 0; i < 4; i++){ const m = S.mig[i]; F.obj("MIG15", m(T), F.pathQ(m, T, T < 2 ? 0 : T < 2.6 ? 180 * (T - 2) / 0.6 * 0 : 0));
    F.contrail(T, -10, m, t => F.pathQ(m, t, 0), { off: [0, -55, 0], rate: 25, life: 5, r0: 6, r1: 70, a: 0.5, seed: 40 + i });
    if (T > 4.2 && T < 5.6) F.guns(T, 4.4 + i * 0.12, 5.4, t => vadd(m(t), qRot(F.pathQ(m, t, 0), [0, 60, -6])), t => vsub(S.b((i * 2 + 1) % 9)(t + 0.3), m(t)), { rate: 9, flash: 14, col: [1, 0.9, 0.5], v: 2300 * K }); }
  F.clouds(vadd(S.c0, [0, 20000, -S.Z]), 70, 320000, F.ft(6000), 3600, 81, [1, 1, 1], 0.85);
};
S.shots = [
  // high above the MiGs: silver swept wings against the deep blue, contrails, the bomber stream far below
  { dur: 2.8, t0: 0.2, t1: 3.0, cam: (T, k) => { const m = S.mig[1](T); return { eye: vadd(m, [520 - 120 * k, 820 + 200 * k, 260 + 80 * k]), target: vlerp(m, S.b(4)(T), 0.05 + 0.3 * k * k), fov: 0.6 }; },
    title: k => ({ main: "NOVEMBER 1950  ·  THE MiG-15", sub: "Swept-wing jets from across the Yalu change the air war overnight.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // the B-29 stream from the side: contrails, gunners firing, MiGs flash through
  { dur: 2.6, t0: 3.2, t1: 5.8, cam: (T, k) => { const c = S.b(4)(T); return { eye: vadd(c, [-3200 + 400 * k, -900 + 800 * k, 400]), target: vadd(c, [0, 400, 0]), fov: 0.5 }; },
    title: k => ({ main: "BLACK THURSDAY  ·  23 OCTOBER 1951", sub: "MiGs tear into the B-29 formations over North Korea.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // tail-gunner view: a MiG slashes past firing, the bomber beside us burns and falls away
  { dur: 2.9333, t0: 4.6, t1: 7.5, cam: (T, k) => { const c = S.b(1)(T); return { eye: vadd(vadd(c, [0, -340, 20]), F.shake(T * 5, 1.6)), target: vadd(c, [500, -1200, -200 - 200 * k]), fov: 0.75, near: 3 }; } },
];
F.scenes.mig = S; })();
