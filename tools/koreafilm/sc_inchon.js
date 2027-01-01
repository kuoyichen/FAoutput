// Inchon, 15 September 1950: battleship and destroyers pound the shore, landing craft run in, Corsairs overhead
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.74, 0.76, 0.80];
S.setup = async () => {
  await F.load(["IOWA", "FLETCH", "SUMN", "LCU1", "F4U"]);
  F.setSun(-0.3, -0.5, 0.55); F.zenith = [0.30, 0.40, 0.60]; F.deep = [0.10, 0.17, 0.18];
  // coast west of Kimpo: walk west to the sea, the fleet lies off it
  const kf = F.field(8); const c = F.toSea(kf.x, kf.y, -2000, 0); S.coast = c;
  const off = (dx, dy) => [c[0] + dx, c[1] + dy];
  S.bb = F.ship("IOWA", off(-15000, -6000), 25, F.kt(6));
  S.dd = [F.ship("FLETCH", off(-6000, 4000), 10, F.kt(10)), F.ship("SUMN", off(-8000, -9000), 15, F.kt(10)), F.ship("FLETCH", off(-9000, 10000), 5, F.kt(10))];
  S.lc = [0, 1, 2, 3, 4, 5].map(i => F.ship("LCU1", off(-9000 + (i % 3) * 900, -2600 + i * 900), 90, F.kt(9)));
  // shore targets: land points just east of the coast
  S.tg = [0, 1, 2, 3, 4, 5, 6, 7].map(i => { const x = c[0] + 2500 + (i * 1371) % 5200, y = c[1] - 7000 + i * 2100; return [x, y, F.gz(x, y)]; });
  S.salvos = [0.6, 2.6, 4.6, 6.6];
  const V = F.kt(260); S.f4u = [0, 1, 2, 3].map(i => T => [c[0] - 19000 + V * T + (i % 2) * 260, c[1] - 1500 + i * 380, F.ft(260) + (i % 2) * 60 - i * 15]);
};
S.world = (T) => {
  F.drawShip(T, S.bb); for (const d of S.dd) F.drawShip(T, d); for (const l of S.lc) F.drawShip(T, l);
  // battleship broadsides: forward turrets toward the shore
  for (const ts of S.salvos){ for (const y of [0.30, 0.20]) F.salvo(T, ts + y * 0.3, t => S.bb.at(t, [S.bb.beam * 0.7, S.bb.len * y, S.bb.beam * 0.35]), qRot(S.bb.q(ts), [0.85, 0.5, 0.12]), 180); }
  S.dd.forEach((d, j) => { for (let n = 0; n < 6; n++) F.salvo(T, 0.3 + j * 0.45 + n * 1.25, t => d.at(t, [d.beam * 0.7, d.len * 0.3, d.beam * 0.4]), qRot(d.q(0), [0.95, 0.3, 0.1]), 60); });
  // shells land on the shore a few seconds later
  S.tg.forEach((p, i) => F.groundHit(T, 1.6 + i * 0.85, p, 700 + (i % 3) * 200, { wind: [40, 30] }));
  for (let i = 0; i < 4; i++) F.obj("F4U", S.f4u[i](T), F.pathQ(S.f4u[i], T, 0), { prop: F.fidx + i });
  F.clouds([S.coast[0], S.coast[1]], 30, 220000, F.ft(4500), 2600, 33, [0.92, 0.92, 0.94], 0.7);
};
S.shots = [
  // high behind the fleet: the battleship fires, the shoreline erupts
  { dur: 3, t0: 0.3, t1: 3.3, cam: (T, k) => { const b = S.bb.pos(T); return { eye: vadd(b, [-2600 + 600 * k, -2600 + 300 * k, 1300 - 150 * k]), target: vlerp(vadd(b, [0, 0, 100]), [S.coast[0] + 3500, S.coast[1] - 2000, 300], 0.22), fov: 0.6 }; },
    title: k => ({ main: "INCHON  ·  15 SEPTEMBER 1950", sub: "Operation Chromite: an amphibious landing far behind the front.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // at the waterline beside the battleship: the forward turrets fire, the shock shakes the lens
  { dur: 2.3, t0: 4.0, t1: 6.3, cam: (T, k) => { const b = S.bb; return { eye: vadd(b.at(T, [b.beam * 3.2, b.len * 0.85 - 150 * k, 90]), F.shake(T * 4, T > 4.6 && T < 5.4 ? 6 : 0.6)), target: b.at(T, [b.beam * 0.4, b.len * 0.2, b.beam * 0.4]), fov: 0.75 }; } },
  // low beside the landing craft: Corsairs scream overhead toward the burning shore
  { dur: 2.5333, t0: 6.3, t1: 8.85, cam: (T, k) => { const l = S.lc[1]; return { eye: vadd(l.at(T, [-260, -320, 30]), F.shake(T, 1.0)), target: vlerp(l.at(T, [250, 4000, 350]), S.f4u[1](T), 0.45 * F.smooth(clamp((k - 0.15) * 1.6, 0, 1))), fov: 0.7, near: 3 }; } },
];
F.scenes.inchon = S; })();
