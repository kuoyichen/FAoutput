// Akagi burns, lists and goes down
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.80, 0.62, 0.50];
S.setup = async () => {
  await F.load(["AKAG", "SBD"]);
  SUN[0] = -0.85; SUN[1] = 0.3; SUN[2] = 0.22; const l = Math.hypot(...SUN); for (let i = 0; i < 3; i++) SUN[i] /= l;
  F.zenith = [0.25, 0.3, 0.48]; F.sunCol = [1, 0.55, 0.25]; F.deep = [0.05, 0.11, 0.17];
  S.cv = F.ship("AKAG", [0, 0], 40, 0);
  S.att = T => { const k = F.smooth(T / 60); return { roll: 3 + 22 * k, pitch: -1 - 7 * k * k, sink: 5 + 150 * k * k }; };
  S.q = T => { const a = S.att(T); return F.att(40, a.pitch, a.roll); };
  S.P = T => vadd(S.cv.pos(0), [0, 0, -S.att(T).sink]);
  S.L = (T, l) => vadd(S.P(T), qRot(S.q(T), l));
  S.deck = F.deckZ("AKAG") - F.shipZ("AKAG");
  S.fires = [[-60, -600], [80, -150], [-120, 300], [40, 820], [-20, -1000], [150, 500]];
  const V = 200 * 1.69 * K; S.sbd = [0, 1, 2].map(i => T => [-3000 + V * 0.5 * (T - 32) + i * -500, -1500 + V * 0.8 * (T - 32) + i * 300, 1500 + i * 120]);
};
S.world = (T) => {
  F.obj("AKAG", S.P(T), S.q(T), { tint: [0.06, 0.05, 0.05, 0.38] });
  for (let i = 0; i < S.fires.length; i++){ const [x, y] = S.fires[i], at = t => S.L(t, [x, y, S.deck + 10]);
    F.emit(T, { t0: 0, rate: 6, life: 14, seed: i * 3 + 1, pos: tb => at(tb), r0: 70, r1: 420, rise: 110, wind: [170, 80], jit: 100, col: [0.09, 0.08, 0.08], a: 0.55,
      colF: k => k < 0.04 ? [1, 0.5, 0.15] : [0.09, 0.08, 0.08], aF: k => k < 0.04 ? 0.9 : 0.55 * (1 - k) });
    F.emit(T, { t0: 0, rate: 24, life: 1.0, seed: i * 7 + 2, pos: tb => at(tb), r0: 50, r1: 120, rise: 120, jit: 160, col: [1, 0.45, 0.12], a: 0.9, add: true }); }
  F.blast(T, 33.5, t => S.L(t, [0, 300, S.deck]), 500, { debris: true });
  for (let i = 0; i < 3; i++) if (T > 28) F.obj("SBD", S.sbd[i](T), F.pathQ(S.sbd[i], T, 0), { prop: F.fidx + i });
  F.clouds([0, 0], 30, 200000, 7000, 2600, 41, [1, 0.8, 0.7], 0.7);
};
S.shots = [
  // wide, low, long lens: the burning carrier lists; three Dauntlesses pull away overhead
  { dur: 2.3, t0: 28, t1: 36, cam: (T, k) => ({ eye: vadd(S.cv.pos(0), [-7600 + 700 * k, 5800 - 300 * k, 420]), target: vadd(S.cv.pos(0), [0, 0, 450]), fov: 0.34 }),
    title: k => ({ main: "AKAGI", sub: "Three carriers burning in six minutes. Hiryu would follow by evening.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // close on the water line: the hull rolls and the sea comes over the deck
  { dur: 2.0, t0: 40, t1: 64, ease: k => F.smooth(k), cam: (T, k) => ({ eye: vadd(S.cv.pos(0), [-3300 + 400 * k, 2300 - 300 * k, 380]), target: vadd(S.cv.pos(0), [0, -200, 120]), fov: 0.5 }), fade: k => Math.max(0, (k - 0.75) * 2.5) },
];
F.scenes.sink = S; })();
