// Coral Sea, 7 May 1942: Shoho twists under the bombs
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.74, 0.79, 0.85];
S.setup = async () => {
  await F.load(["SHOH", "SBD", "TBF", "MK82"]);
  F.zenith = [0.26, 0.42, 0.68]; F.deep = [0.05, 0.2, 0.3];
  S.cv = F.ship("SHOH", [0, 0], 60, 28 * 1.69 * K, { turn: 5 });
  S.deck = F.deckZ("SHOH") - F.shipZ("SHOH");
  // near misses and hits (time, local x/y on the ship or offset in the water)
  S.miss = [[0.4, [900, 300]], [1.0, [-700, -500]], [1.5, [500, 900]], [2.4, [-600, 600]]];
  S.hits = [[1.9, [0, -200]], [2.7, [40, 350]], [3.3, [-30, -550]]];
  // a diving SBD that crosses the first shot
  const V = 1050; S.sbd = T => vadd(S.cv.pos(1.9), vadd([-2600, -3000, 6500], vmul([0.35, 0.42, -0.84], V * (T - 0.1) * 1.0)));
  S.sbdQ = T => F.pathQ(S.sbd, T, 0);
  // a TBF passing the second camera
  const VT = 160 * 1.69 * K; S.tbf = T => vadd(S.cv.pos(2.6), [-2500 + VT * (T - 2.2), -1400 + 0.2 * VT * (T - 2.2), 160]);
};
S.world = (T) => {
  F.drawShip(T, S.cv); F.shipAA(T, S.cv, { n: 5, flak: 4 });
  for (const [t, o] of S.miss) F.splash(T, t, vadd(S.cv.pos(t), [o[0], o[1], 0]), 650);
  for (const [t, o] of S.hits){ const at = tt => S.cv.at(tt, [o[0], o[1], S.deck]); F.blast(T, t, at, 220, { debris: true });
    if (T > t) F.emit(T, { t0: t + 0.2, rate: 10, life: 9, seed: t * 5, pos: tb => at(tb), r0: 50, r1: 260, rise: 110, wind: [120, -60], jit: 60, col: [0.11, 0.1, 0.09], a: 0.5 }); }
  F.obj("SBD", S.sbd(T), S.sbdQ(T), { prop: F.fidx });
  if (T > 2.2) F.obj("TBF", S.tbf(T), F.pathQ(S.tbf, T, -15), { prop: F.fidx + 1 });
  F.clouds([0, 0], 30, 200000, 7000, 2400, 51);
};
S.shots = [
  // high above: the carrier carves a curve, bomb splashes ring it, a Dauntless dives through the frame
  { dur: 2.0, t0: 0.3, t1: 2.1, cam: (T, k) => ({ eye: vadd(S.cv.pos(T), [-2400 + 400 * k, -3600 + 300 * k, 4200 - 200 * k]), target: S.cv.pos(T), fov: 0.62 }),
    title: k => ({ main: "CORAL SEA  ·  7 MAY 1942", sub: "Shoho, the first Japanese carrier sunk in the war.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // low across the water: hits on deck, an Avenger roars past the lens
  { dur: 2.0, t0: 2.1, t1: 3.9, cam: (T, k) => ({ eye: S.cv.at(T, [-3200, 400 - 300 * k, 260]), target: vlerp(vadd(S.cv.pos(T), [0, 0, 200]), S.tbf(T), 0.15 * F.smooth(k)), fov: 0.55 }) },
];
F.scenes.coral = S; })();
