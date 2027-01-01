// Night, 29 November 1944: USS Archerfish (Balao class) torpedoes Shinano
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.16, 0.19, 0.28];
S.setup = async () => {
  await F.load(["SHIN", "BALAO", "TORP"]);
  SUN[0] = 0.2; SUN[1] = -0.9; SUN[2] = 0.35; const l = Math.hypot(...SUN); for (let i = 0; i < 3; i++) SUN[i] /= l;   // moonlight
  F.zenith = [0.03, 0.05, 0.11]; F.sunCol = [0.5, 0.55, 0.7]; F.deep = [0.02, 0.05, 0.09];
  S.cv = F.ship("SHIN", [0, 0], 90, 20 * 1.69 * K);
  S.sub = F.ship("BALAO", [800, -5200], 0, 3 * 1.69 * K);
  S.TV = 1100;
  S.torps = [0, 1, 2, 3].map(i => { const t0 = 0.3 + i * 0.35, p0 = S.sub.at(t0, [0, S.sub.len * 0.45, -10]);
    const ty = S.cv.pos(0)[1] - S.cv.beam * 0.5, th = t0 + (ty - p0[1]) / S.TV; const hx = S.cv.pos(th)[0] + (i - 1.5) * 420;
    const p1 = [hx, ty, 0]; const dur = vlen(vsub(p1, p0)) / S.TV; return { t0, p0, p1, th: t0 + dur }; });
};
S.world = (T) => {
  F.drawShip(T, S.cv, { tint: [0.02, 0.03, 0.06, 0.35] }); F.drawShip(T, S.sub, { tint: [0.02, 0.03, 0.06, 0.25] });
  for (const t of S.torps){ F.torpTrack(T, t.t0, t.th, t.p0, t.p1, 11);
    F.splash(T, t.th, t.p1, 1200);
    F.blast(T, t.th + 0.15, () => vadd(t.p1, [0, 30, 60]), 280);
    if (T > t.th) F.emit(T, { t0: t.th + 0.3, rate: 8, life: 8, seed: t.th, pos: tb => vadd(S.cv.pos(tb), [t.p1[0] - S.cv.pos(t.th)[0], -S.cv.beam * 0.3, 120]), r0: 50, r1: 300, rise: 90, jit: 60,
      col: [0.08, 0.08, 0.09], a: 0.6, colF: k => k < 0.08 ? [1, 0.5, 0.15] : [0.08, 0.08, 0.09], aF: k => k < 0.08 ? 0.9 : 0.6 * (1 - k) }); }
};
S.shots = [
  // behind the submarine's bridge: the giant's silhouette on the horizon, four wakes running out
  { dur: 1.7, t0: 0.1, t1: 2.6, cam: (T, k) => ({ eye: S.sub.at(T, [60, -380, 160]), target: vadd(S.cv.pos(T), [0, 0, 250]), fov: 0.5 }),
    title: k => ({ main: "SHINANO  ·  29 NOVEMBER 1944", sub: "The largest carrier ever built, sunk on her first voyage by the submarine Archerfish.", a: Math.min(1, k * 4, (1 - k) * 4) }), fade: k => Math.max(0, 1 - k * 5) },
  // broadside: the columns walk along the hull
  { dur: 1.9, t0: 0, t1: 0, cam: (T, k) => ({ eye: vadd(S.cv.pos(T), [-500 + 300 * k, -4600, 300]), target: vadd(S.cv.pos(T), [0, 0, 300]), fov: 0.62 }) },
];
const s0 = S.setup; S.setup = async () => { await s0(); S.shots[1].t0 = S.torps[0].th - 0.4; S.shots[1].t1 = S.torps[3].th + 1.4; };
F.scenes.shinano = S; })();
