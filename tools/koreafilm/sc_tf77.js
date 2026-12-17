// Task Force 77, 3 July 1950: F9F Panthers launch from USS Valley Forge (Essex class) in the Sea of Japan
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.72, 0.79, 0.88];
S.setup = async () => {
  await F.load(["ESSEX", "FLETCH", "SUMN", "F9F", "F4U"]);
  F.setSun(0.5, 0.6, 0.6); F.zenith = [0.22, 0.38, 0.66]; F.deep = [0.04, 0.15, 0.28];
  // open sea east of Wonsan
  const w = F.field(7); const c = F.toSea(w.x, w.y, 2000, 0); const p0 = [c[0] + 60000, c[1] - 20000];
  const V = F.kt(28); S.cv = F.ship("ESSEX", p0, 10, V);
  S.es = [F.ship("FLETCH", [p0[0] + 5200, p0[1] - 1500], 10, V), F.ship("SUMN", [p0[0] - 4800, p0[1] - 3500], 10, V), F.ship("FLETCH", [p0[0] + 900, p0[1] + 7000], 10, V)];
  S.deck = F.deckZ("ESSEX") - F.shipZ("ESSEX"); S.gz9 = F.gearH("F9F"); S.gz4 = F.gearH("F4U"); S.L = S.cv.len;
  // F9F catapult run along the bow (ship coords x right, y fwd, z up): 2.2 s from y0, then climbs out
  const y0 = S.L * 0.18;
  S.f9l = t => { const s = Math.max(0, t), run = Math.min(s, 1.4); let y = y0 + 0.5 * 950 * run * run + (s > 1.4 ? 1330 * (s - 1.4) : 0);
    return [-S.cv.beam * 0.12, y, S.deck + S.gz9 + (s > 1.4 ? 60 * (s - 1.4) + 120 * (s - 1.4) ** 2 : 0)]; };
  S.f9 = T => S.cv.at(T, S.f9l(T - 1.0));
  S.f9b = T => S.cv.at(T, vadd(S.f9l(T - 3.4), [S.cv.beam * 0.2, 0, 0]));
  S.park = []; for (let r = 0; r < 4; r++) for (const x of [-0.25, 0.05, 0.3]) S.park.push([x * S.cv.beam * 1.4, -S.L * 0.30 - r * 120]);
};
S.world = (T) => {
  F.drawShip(T, S.cv); for (const e of S.es) F.drawShip(T, e);
  const q = S.cv.q(T);
  for (const [f, t0] of [[S.f9, 1.0], [S.f9b, 3.4]]){ const s = T - t0, pitch = s < 1.4 ? 0 : Math.min(12, (s - 1.4) * 10);
    F.obj("F9F", f(T), qMul(q, F.att(0, pitch, 0)), { gear: s < 2.2 });
    if (s > -0.5) F.contrail(T, t0 - 0.5, f, () => qMul(S.cv.q(T), F.att(0, pitch, 0)), { off: [0, -60, 2], rate: 30, life: 0.9, r0: 8, r1: 45, minR: 10, col: [0.8, 0.78, 0.75], a: 0.25 }); }
  for (let i = 0; i < S.park.length; i++) F.obj("F4U", S.cv.at(T, [S.park[i][0], S.park[i][1], S.deck + S.gz4]), q, { gear: true, prop: i });
  F.clouds([S.cv.pos(0)[0], S.cv.pos(0)[1] + 30000], 45, 260000, F.ft(3500), 2600, 77, [1, 1, 1], 0.8);
};
S.shots = [
  // low long lens across the swell: the carrier and her destroyers turn into the wind
  { dur: 1.9, t0: 0, t1: 2.0, cam: (T, k) => { const c = S.cv.pos(T); return { eye: vadd(c, [-9000 + 700 * k, 5500 - 500 * k, 160]), target: vadd(c, [600, -900, 300]), fov: 0.34 }; },
    title: k => ({ main: "TASK FORCE 77  ·  3 JULY 1950", sub: "Panthers from USS Valley Forge fly the Navy's first jet combat strike.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // on deck beside the catapult: the Panther runs at the camera and is gone off the bow
  { dur: 2.2667, t0: 2.5, t1: 4.8, cam: (T, k) => ({ eye: vadd(S.cv.at(T, [S.cv.beam * 0.42, S.L * 0.49, S.deck + 16]), F.shake(T * 3, T > 3.4 && T < 4.6 ? 2.5 : 0.5)), target: vlerp(S.cv.at(T, [0, S.L * 0.1, S.deck + 40]), S.f9b(T), F.smooth(clamp((T - 3.6) / 1.0, 0, 1))), fov: 0.8, near: 3 }) },
  // wide off the bow: both Panthers climb away over the fleet
  { dur: 1.4, t0: 5.0, t1: 6.4, cam: (T, k) => { const f = S.f9b(T), q = S.cv.q(T); return { eye: vadd(f, qRot(q, [-300 + 60 * k, 420 - 90 * k, -30])), target: vlerp(f, vadd(S.cv.pos(T), [0, 0, 200]), 0.25), fov: 0.7, near: 3 }; } },
];
F.scenes.tf77 = S; })();
