// Battle of Britain, 1940: Spitfires and Hurricanes into the Heinkels over the Channel
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.74, 0.8, 0.86];
S.setup = async () => {
  await F.load(["HE111", "SPIT", "HURR"]);
  F.zenith = [0.24, 0.4, 0.66];
  const Z = 7000 * K, V = 180 * 1.69 * K, H = 315;
  S.c0 = [500000, 1320000, Z]; const d = F.dirOf(H, 0), r = [d[1], -d[0], 0];
  S.he = [[0, 0, 0], [-500, -420, -40], [-500, 420, 30], [-1000, -840, -60], [-1000, 840, 40], [-1500, 0, -20]].map(o => T => vadd(S.c0, vadd(vmul(d, V * T + o[0]), vadd(vmul(r, o[1]), [0, 0, o[2] + Math.sin(T + o[1]) * 10]))));
  S.qh = F.att(H, 0, 0);
  // Spitfire closing on the right-hand Heinkel from astern
  S.sp = T => vadd(S.he[2](T), vadd(vmul(d, -700 + 260 * T), vadd(vmul(r, 120 - 30 * T), [0, 0, 60 - 20 * T])));
  // Hurricane slashing across the formation
  S.hu = T => vadd(S.he[0](T), vadd(vmul(r, 2600 - 1900 * (T - 1.4)), vadd(vmul(d, -300 + 200 * (T - 1.4)), [0, 0, 400 - 260 * (T - 1.4)])));
};
S.world = (T) => {
  for (let i = 0; i < S.he.length; i++) F.obj("HE111", S.he[i](T), S.qh, { prop: F.fidx + i });
  F.obj("SPIT", S.sp(T), F.pathQ(S.sp, T, 8), { prop: F.fidx + 7 });
  F.guns(T, 0.3, 1.3, t => S.sp(t), t => vsub(S.he[2](t + 0.1), S.sp(t)), { rate: 26, flash: 9 });
  if (T > 0.9) F.trail(T, 0.9, t => vadd(S.he[2](t), [0, 0, 0]), { rate: 30, life: 3, r0: 14, r1: 90, col: [0.85, 0.85, 0.85], a: 0.5 });
  if (T > 1.2) F.obj("HURR", S.hu(T), F.pathQ(S.hu, T, -50), { prop: F.fidx + 8 });
  F.guns(T, 1.7, 2.4, t => S.hu(t), t => vsub(S.he[0](t + 0.1), S.hu(t)), { rate: 26, flash: 9 });
  F.clouds(S.c0, 40, 200000, 2600 * K, 2600, 81, [1, 1, 1], 0.75);
};
S.shots = [
  // over the Spitfire's shoulder: eight Brownings into the Heinkel, it starts to stream
  { dur: 1.6, t0: 0.1, t1: 1.6, cam: (T, k) => { const p = S.sp(T), q = F.pathQ(S.sp, T, 8); return { eye: vadd(vadd(p, qRot(q, [-35, -130, 35])), F.shake(T * 4, 1)), target: S.he[2](T), up: qRot(q, [0, 0, 1]), fov: 0.65, near: 4 }; },
    title: k => ({ main: "BATTLE OF BRITAIN  ·  1940", sub: "Never was so much owed by so many to so few.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // ahead and below the bombers: a Hurricane cuts across their noses
  { dur: 1.6, t0: 1.5, t1: 2.8, cam: (T, k) => { const c = S.he[0](T); return { eye: vadd(c, vadd(vmul(F.dirOf(315, 0), 1500 - 200 * k), [0, 0, -260])), target: vadd(c, [0, 0, 80]), fov: 0.7 }; } },
];
F.scenes.britain = S; })();
