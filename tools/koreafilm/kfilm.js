// Korean War trailer helpers on top of ../ww2film/film.js
(() => { const F = FILM, K = F.K, D2R = Math.PI / 180;
F.kt = kt => kt * 1.69 * K;            // knots -> units/s
F.ft = ft => ft * K;                    // feet -> units
F.gz = (x, y) => Math.max(0, groundAt(x, y).h);
F.field = i => world.fields[i];
// first sea point walking from (x,y) in direction (dx,dy) (units per step)
F.toSea = (x, y, dx, dy, n = 400) => { for (let i = 0; i < n; i++){ if (terrainH(x, y) < 0) return [x, y]; x += dx; y += dy; } return [x, y]; };
F.setSun = (x, y, z) => { SUN[0] = x; SUN[1] = y; SUN[2] = z; const l = Math.hypot(...SUN); for (let i = 0; i < 3; i++) SUN[i] /= l; };
// contrail / jet exhaust haze behind an aircraft program-like pos/q
F.contrail = (T, t0, pos, q, opt = {}) => { const off = opt.off || [0, -60, 0];
  F.emit(T, { t0, rate: (opt.rate || 22) * 4, life: opt.life || 6, seed: opt.seed || 1, pos: tb => vadd(pos(tb), qRot(q(tb), off)),
    r0: Math.max(opt.minR ?? 26, (opt.r0 || 8) * 2.2), r1: Math.max(opt.r1 || 90, 70), rise: 0, col: opt.col || [0.97, 0.97, 0.99], a: opt.a || 0.45, aF: k => (opt.a || 0.45) * (1 - k) * Math.min(1, k * 12) }); };
// wingtip vapour lines in a hard turn (tips are the CE points of the jet SH: x, fwd, up)
F.vapor = (T, t0, t1, pos, q, tip, a = 0.55) => { if (T < t0 || T > t1 + 0.3) return; const fade = Math.min(1, (T - t0) * 4, (t1 + 0.3 - T) * 4), p = pos(T), qq = q(T);
  for (const sx of [-1, 1]) for (let i = 0; i < 70; i++){ const k = i / 70; F.puff(vadd(p, qRot(qq, [sx * tip[0] * (1 - k * 0.02), tip[1] - i * 5, tip[2] + k * 4])), 5 + k * 8, [1, 1, 1], a * fade * (1 - k), false, false, i * 0.37 + sx); } };
// ground hit: fireball + dust + smoke column at a ground point
F.groundHit = (T, t0, p, size, opt = {}) => { F.blast(T, t0, () => p, size, { debris: true });
  if (T > t0) F.emit(T, { t0: t0 + 0.2, t1: t0 + (opt.burn || 30), rate: opt.rate || 8, life: opt.life || 10, seed: t0 * 7 + p[0] % 13, pos: () => vadd(p, [0, 0, 10]), r0: size * 0.2, r1: size * 1.3, rise: size * 0.35, wind: opt.wind || [60, 20], jit: size * 0.4,
    col: opt.col || [0.16, 0.14, 0.12], a: 0.55 }); };
// big gun salvo from a ship-local point: flash, brown cordite cloud
F.salvo = (T, t0, at, dir, size) => { const age = T - t0; if (age < 0) return;
  if (age < 0.25) F.puff(vadd(at(t0), vmul(dir, size * 0.8)), size * (0.8 + age * 4), [1, 0.75, 0.35], 1 - age / 0.25, true);
  F.emit(T, { t0, t1: t0 + 0.25, rate: 40, life: 5, seed: t0 * 3, pos: (tb, i, r) => vadd(at(t0), vmul(dir, size * (0.6 + r * 2.2))), r0: size * 0.4, r1: size * 1.6, rise: 20, wind: [40, 20],
    col: [0.55, 0.47, 0.38], a: 0.6 }); };
})();
