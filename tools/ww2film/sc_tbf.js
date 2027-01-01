// Midway, morning: Torpedo 8's Avengers skim the sea toward Hiryu; Zeros fall on them
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.70, 0.76, 0.84];
S.setup = async () => {
  await F.load(["HIRY", "SORY", "TBF", "ZERO21"]);
  F.zenith = [0.28, 0.42, 0.66]; F.deep = [0.06, 0.18, 0.28];
  S.cv = F.ship("HIRY", [0, 0], 330, 28 * 1.69 * K, { turn: -3 }); S.cv2 = F.ship("SORY", [9000, -6000], 330, 28 * 1.69 * K);
  const V = 150 * 1.69 * K;   // 150 kt
  S.tbf = T => [-14000 + V * T, 4500 + 120 * T, 130 - (T > 2.7 ? 105 * (T - 2.7) ** 2 : 0)];
  S.tImpact = 2.7 + Math.sqrt(130 / 105);
  S.tbf2 = T => vadd(S.tbf(T), [-700, -1100, 20]);
  S.zero = T => { const b = S.tbf(Math.min(T, 2.7)), k = F.smooth(Math.min(1, T / 2.5));
    const rel = vlerp([-2400, 600, 1500], [-260, 30, 70], k); const p = vadd(b, rel); if (T > 2.6) p[2] += (T - 2.6) ** 2 * 300; if (T > 2.7) p[0] += (T - 2.7) * V; return p; };
};
S.world = (T) => {
  F.drawShip(T, S.cv); F.drawShip(T, S.cv2);
  F.shipAA(T, S.cv, { n: 7, flak: 5 }); F.shipAA(T, S.cv2, { n: 4, flak: 2, seed: 9 });
  const hit = T > 2.5;
  if (T < S.tImpact){ const q = F.pathQ(S.tbf, T, hit ? 25 * Math.min(1, T - 2.5) : 0); F.obj("TBF", S.tbf(T), q, { prop: F.fidx });
    F.trail(T, 0, t => vadd(S.tbf(t), [0, 0, -125]), { t1: S.tImpact, rate: 12, life: 1.2, r0: 20, r1: 70, col: [0.9, 0.93, 0.96], a: 0.25 }); }   // prop wash spray
  if (hit) F.trail(T, 2.5, S.tbf, { t1: S.tImpact, rate: 40, life: 3, r0: 18, r1: 90, fire: true });
  F.splash(T, S.tImpact, S.tbf(S.tImpact), 500);
  F.obj("TBF", S.tbf2(T), F.pathQ(S.tbf2, T, 0), { prop: F.fidx + 1 });
  F.obj("ZERO21", S.zero(T), F.pathQ(S.zero, T, -10), { prop: F.fidx + 2 });
  F.guns(T, 1.7, 2.6, t => vadd(S.zero(t), qRot(F.pathQ(S.zero, t, 0), [0, 70, 5])), t => vsub(S.tbf(t + 0.15), S.zero(t)), { rate: 20 });
  F.clouds([0, 0], 30, 200000, 6000, 2400, 21);
};
S.shots = [
  // low behind the Avenger's wing, spray, the carrier ahead throwing up flak
  { dur: 2.0, t0: 0, t1: 2.0, cam: (T, k) => { const p = S.tbf(T), q = F.pathQ(S.tbf, T, 0); return { eye: vadd(vadd(p, qRot(q, [-95, -190, 28])), F.shake(T * 2, 1.2)), target: vlerp(p, vadd(S.cv.pos(T), [0, 0, 300]), 0.08), fov: 0.75, near: 4 }; } },
  // wider, long lens from the side: the Zero closes, fires, the Avenger burns and goes in
  { dur: 2.3, t0: 1.6, t1: 4.0, cam: (T, k) => { const p = S.tbf(Math.min(T, S.tImpact)); return { eye: vadd(p, [300 - 250 * k, -1500, 160]), target: vadd(p, [0, 0, 80]), fov: 0.5 }; } },
];
F.scenes.tbf = S; })();
