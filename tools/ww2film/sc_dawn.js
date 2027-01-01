// Dawn, 4 June 1942: Kido Butai steams toward Midway, a Zero launches from Akagi
(() => { const F = FILM, S = {}, K = F.K;
S.sky = [0.86, 0.66, 0.50];
S.setup = async () => {
  await F.load(["AKAG", "SORY", "HIRY", "SHOK", "ZERO21"]);
  SUN[0] = 0.92; SUN[1] = 0.25; SUN[2] = 0.30; const l = Math.hypot(...SUN); for (let i = 0; i < 3; i++) SUN[i] /= l;
  F.zenith = [0.22, 0.32, 0.52]; F.sunCol = [1, 0.62, 0.3]; F.deep = [0.06, 0.13, 0.2];
  const H = 120, V = 26 * 1.69 * K;   // 26 kt
  S.ships = [F.ship("AKAG", [0, 0], H, V), F.ship("SORY", [-5200, -3000], H, V), F.ship("HIRY", [-9000, -7500], H, V), F.ship("SHOK", [4500, -6500], H, V)];
  S.deck = F.deckZ("AKAG"); S.gz = F.gearH("ZERO21");
  // Zero take-off run in Akagi coordinates (x right, y fwd, z up)
  S.zl = t => [-40, -250 + 560 * t + 60 * t * t, S.deck + S.gz + Math.max(0, t - 1.7) ** 2 * 140];
  S.zero = T => S.ships[0].at(T, vsub(S.zl(T), [0, 0, F.shipZ("AKAG")]));
  S.parked = [[-90, -700], [60, -760], [-90, -900], [60, -960], [-15, -1080]];
};
S.world = (T, shot) => {
  for (const sh of S.ships) F.drawShip(T, sh);
  const A = S.ships[0], q = A.q(T);
  const zp = S.zl(T), pitch = Math.min(9, Math.max(0, (T - 1.5) * 9));
  F.obj("ZERO21", S.zero(T), qMul(q, F.att(0, pitch, 0)), { gear: T < 2.4, prop: F.fidx });
  for (const [x, y] of S.parked) F.obj("ZERO21", A.at(T, [x, y, S.deck + S.gz - F.shipZ("AKAG")]), qMul(q, F.att(0, 0, 0)), { gear: true, prop: F.fidx + x });
  F.clouds([0, 30000], 40, 260000, 7000, 2600, 11, [1, 0.86, 0.75], 0.75);
};
S.shots = [
  // skimming the sea toward the carriers, long lens, sunrise behind them
  { dur: 2.6, t0: 0, t1: 2.6, cam: (T, k) => { const A = S.ships[0];
      return { eye: vadd(A.at(T, [-6200 + 600 * k, -5600 + 1200 * k, 0]), [0, 0, 90 + 40 * k]), target: A.at(T, [-1500, 2500, 300]), fov: 0.42 }; },
    title: k => ({ main: "MIDWAY  ·  4 JUNE 1942", sub: "Kido Butai, 04:30. Four carriers turn into the wind.", a: Math.min(1, (k - 0.1) * 4, (1 - k) * 5) }),
    fade: k => Math.max(0, 1 - k * 3.5) },
  // on Akagi's deck: a Zero runs at the camera and lifts off over it
  { dur: 2.4, t0: 0.2, t1: 2.6, cam: (T, k) => { const A = S.ships[0];
      return { eye: vadd(A.at(T, [190, 1180, S.deck + 22 - F.shipZ("AKAG")]), F.shake(T, 0.6)), target: vlerp(A.at(T, [0, -500, S.deck + 30]), S.zero(T), F.smooth(k * 1.2)), fov: 0.75, near: 3 }; } },
];
const vlerp = F.vlerp;
F.scenes.dawn = S; })();
