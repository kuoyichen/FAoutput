// Midway, afternoon: Hiryu's Kates put torpedoes into Yorktown
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.72, 0.77, 0.83];
S.setup = async () => {
  await F.load(["YORK", "B5N", "TORP"]);
  F.zenith = [0.3, 0.44, 0.68]; F.deep = [0.06, 0.18, 0.28];
  S.cv = F.ship("YORK", [0, 0], 0, 20 * 1.69 * K);
  const V = 140 * 1.69 * K;
  S.tr = 2.2;   // release
  S.b = [0, 1, 2].map(i => T => [-7600 + V * T + i * -500, 800 + i * 1200 - i * i * 200, 330 + i * 30 + (T > S.tr + 0.3 ? (T - S.tr - 0.3) ** 2 * 120 : 0)]);
  S.lead = { pos: S.b[0], vel: T => vsub(S.b[0](T + 0.01), S.b[0](T)).map(x => x * 100), q: T => F.pathQ(S.b[0], T, 0) };
  S.torp = F.drop(S.lead, S.tr, { drag: 0.15 });
  S.tw = S.torp.tAt(0); S.pw = S.torp.pos(S.tw);
  S.TV = 900;   // torpedo run speed (sped up for the cut)
  // the torpedo runs east; Yorktown is placed so it meets the hull amidships
  const run = Math.abs(S.cv.pos(0)[0] - S.pw[0]) - S.cv.beam * 0.5;
  S.th = S.tw + run / S.TV;
  S.cv = F.ship("YORK", [0, S.pw[1] - 20 * 1.69 * K * S.th], 0, 20 * 1.69 * K);
  S.tp = T => [Math.min(S.pw[0] + S.TV * (T - S.tw), S.cv.pos(S.th)[0] - S.cv.beam * 0.5), S.pw[1], -6];
  S.hit = S.tp(S.th);
};
S.world = (T) => {
  F.drawShip(T, S.cv); F.shipAA(T, S.cv, { n: 9, flak: 5 });
  for (let i = 0; i < 3; i++){ const p = S.b[i]; F.obj("B5N", p(T), F.pathQ(p, T, T > S.tr + 0.3 && i === 0 ? -30 * Math.min(1, T - S.tr - 0.3) : 0), { prop: F.fidx + i }); }
  if (T < S.tr) F.obj("TORP", vadd(S.lead.pos(T), qRot(S.lead.q(T), [0, 15, -32])), S.lead.q(T));
  else if (T < S.tw) F.obj("TORP", S.torp.pos(T), S.torp.q(T));
  F.splash(T, S.tw, S.pw, 220);
  if (T > S.tw) F.torpTrack(T, S.tw, S.th, S.pw, S.hit, 22);
  F.splash(T, S.th, vadd(S.hit, [0, 0, 0]), 1600);
  F.blast(T, S.th + 0.25, t => vadd(S.cv.pos(t), [-S.cv.beam * 0.45, S.hit[1] - S.cv.pos(S.th)[1], 80]), 260);
  if (T > S.th) F.emit(T, { t0: S.th + 0.4, rate: 12, life: 10, seed: 5, pos: tb => vadd(S.cv.pos(tb), [-S.cv.beam * 0.4, S.hit[1] - S.cv.pos(S.th)[1], 120]), r0: 60, r1: 400, rise: 120, wind: [40, -20], jit: 80, col: [0.12, 0.11, 0.1], a: 0.7 });
  F.clouds([0, 0], 30, 200000, 6000, 2400, 31);
};
S.shots = [
  // from Yorktown's gun gallery: three Kates low on the water, tracers reaching out
  { dur: 1.7, t0: 0.2, t1: 1.9, cam: (T, k) => ({ eye: vadd(S.cv.at(T, [-S.cv.beam * 0.5 - 20, 300, 130]), F.shake(T, 1)), target: vadd(S.b[1](T), [0, 0, 60]), fov: 0.16 }),
    title: k => ({ main: "YORKTOWN", sub: "Hiryu strikes back.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // close beside the lead Kate: the torpedo falls away and splashes in
  { dur: 1.6, t0: 1.6, t1: S => 0, cam: (T, k) => { const p = S.lead.pos(Math.min(T, S.tr + 0.4)); return { eye: vadd(p, [-150 + 300 * k, -380, -20 - 40 * k]), target: vlerp(vadd(p, [0, 0, -30]), S.torp.pos(Math.max(T, S.tr)), F.smooth(k * 1.2) * 0.8), fov: 0.65, near: 4 }; } },
  // low by the hull: the wake races in, the water column goes up
  { dur: 2.2, t0: 0, t1: 0, cam: (T, k) => ({ eye: vadd(S.hit, [-2600, -2400, 420]), target: vlerp(S.tp(T), vadd(S.hit, [0, 0, 250]), F.smooth(k * 1.3)), fov: 0.5 }) },
];
const s0 = S.setup; S.setup = async () => { await s0(); S.shots[1].t1 = S.tw + 0.5; S.shots[2].t0 = S.th - 1.4; S.shots[2].t1 = S.th + 1.6; };
F.scenes.b5n = S; })();
