// Philippine Sea, June 1944: Hellcats tear into the Japanese raid
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.70, 0.77, 0.86];
S.setup = async () => {
  await F.load(["F6F", "ZERO21", "TAIH"]);
  F.zenith = [0.2, 0.36, 0.66]; F.deep = [0.05, 0.18, 0.3];
  const Z = 14000 * K, V = 300 * 1.69 * K;
  S.zero = T => [V * T * 0.95 + Math.sin(T * 1.3) * 300, Math.cos(T * 1.1) * 200, Z + Math.sin(T * 0.9) * 150 - (T > 1.9 ? 260 * (T - 1.9) ** 2 : 0)];
  S.hell = T => [V * T - 520 + Math.sin((T - 0.25) * 1.3) * 300, Math.cos((T - 0.25) * 1.1) * 200 - 30, Z + 40 + Math.sin((T - 0.25) * 0.9) * 150];
  // other falling Zeros and Hellcats in the wide shot
  S.fall = [0, 1, 2, 3, 4].map(i => { const p0 = [6000 + i * 2500, (i % 2 ? 1 : -1) * (3000 + i * 900), Z - 1500 - i * 900], t0 = 1.2 + i * 0.3, d = [0.4, (i % 2 ? -0.3 : 0.3), -0.5];
    return { t0, p: T => vadd(vadd(p0, [V * T, 0, 0]), vadd(vmul(d, 900 * (T - t0)), [0, 0, -120 * Math.max(0, T - t0) ** 2])) }; });
  S.fly = [0, 1, 2, 3].map(i => T => [V * T + 4000 + i * 600, -6000 + i * 900 + 300 * T, Z + 2500 - i * 300]);
};
S.world = (T) => {
  const zq = F.pathQ(S.zero, T, null), hq = F.pathQ(S.hell, T, null);
  F.obj("ZERO21", S.zero(T), zq, { prop: F.fidx });
  F.obj("F6F", S.hell(T), hq, { prop: F.fidx + 1 });
  F.guns(T, 1.1, 2.1, t => vadd(S.hell(t), qRot(F.pathQ(S.hell, t, null), [30, 80, 0])), t => vsub(S.zero(t + 0.2), S.hell(t)), { rate: 24, flash: 12 });
  F.guns(T, 1.1, 2.1, t => vadd(S.hell(t), qRot(F.pathQ(S.hell, t, null), [-30, 80, 0])), t => vsub(S.zero(t + 0.2), S.hell(t)), { rate: 24, flash: 12 });
  if (T > 1.7) F.trail(T, 1.7, S.zero, { rate: 40, life: 3, r0: 14, r1: 80, fire: true });
  F.blast(T, 1.75, () => S.zero(1.75), 90);
  for (const f of S.fall) if (T > f.t0 - 2){ const p = f.p(Math.max(T, f.t0 - 2)); F.obj("ZERO21", p, F.pathQ(f.p, Math.max(T, f.t0 - 2), 40)); if (T > f.t0) F.trail(T, f.t0, f.p, { rate: 15, life: 5, r0: 30, r1: 160, fire: true }); }
  for (let i = 0; i < 4; i++) F.obj("F6F", S.fly[i](T), F.pathQ(S.fly[i], T, 0), { prop: F.fidx + i });
  F.clouds([20000, 0], 50, 300000, 9000, 3200, 61);
};
S.shots = [
  // locked behind the Hellcat: six .50s walk into the Zero, it bursts into flame
  { dur: 2.1, t0: 0.4, t1: 2.5, cam: (T, k) => { const h = S.hell(T), q = F.pathQ(S.hell, T, null); return { eye: vadd(vadd(h, qRot(q, [25, -120, 35])), F.shake(T * 3, T > 1.1 && T < 2.1 ? 2 : 0.6)), target: vlerp(vadd(h, qRot(q, [0, 600, 10])), S.zero(T), 0.5), up: qRot(q, [0, 0, 1]), fov: 0.75, near: 4 }; },
    title: k => ({ main: "PHILIPPINE SEA  ·  JUNE 1944", sub: "The Great Marianas Turkey Shoot.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // wide: the sky full of falling Zeros and smoke trails, Hellcats sweeping through
  { dur: 2.0, t0: 2.0, t1: 4.0, cam: (T, k) => ({ eye: vadd([V0 * T, 0, 0], [2000 + 900 * k, -5200, 14000 * K + 900]), target: vadd([V0 * T, 0, 0], [10000, 0, 14000 * K - 2500]), fov: 0.6 }) },
];
const V0 = 300 * 1.69 * K;
F.scenes.marianas = S; })();
