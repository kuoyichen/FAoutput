// Interdiction, 1952: F-84 Thunderjets dive on bridges and rail lines in the valleys
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.72, 0.76, 0.82];
S.setup = async () => {
  await F.load(["F84", "MK82"]);
  F.setSun(0.3, -0.7, 0.5); F.zenith = [0.22, 0.34, 0.6];
  // a river bend (rail bridge) south of Sunan / Pyongyang
  const sn = F.field(1), bx = sn.x - 20000 + 41800, by = sn.y - 80000 - 22000; const best = [bx, by, F.gz(bx, by)];
  S.tg = best; const V = F.kt(380); S.V = V;
  // roll-in from 9,000 ft heading west, 40 deg dive, release at ~2,500 ft above the target, pull out
  const base = [{ t: 0, hdg: 270, pitch: 0, roll: 0, spd: V }, { t: 1.0, hdg: 270, pitch: 0, roll: 0, spd: V }, { t: 1.8, hdg: 270, pitch: -10, roll: 150, spd: V }, { t: 2.8, hdg: 270, pitch: -40, roll: 10, spd: V * 1.1 }, { t: 5, hdg: 270, pitch: -40, roll: 0, spd: V * 1.25 }];
  const z0 = best[2] + F.ft(9000);
  let lead = F.program(base, [0, 0, z0], { tail: 20 }); let tr = 2.8; while (lead.pos(tr)[2] - lead.pos(0)[2] > -F.ft(6300)) tr += 0.02;
  S.tr = tr;
  const full = [...base.filter(k => k.t < tr), { t: tr, hdg: 270, pitch: -40, roll: 0, spd: V * 1.2 }, { t: tr + 2.2, hdg: 270, pitch: 15, roll: 0, spd: V * 1.1 }, { t: tr + 6, hdg: 240, pitch: 20, roll: -30, spd: V }];
  lead = F.program(full, [0, 0, z0], { tail: 20 });
  // shift so the bomb lands on the target
  const b = F.drop(lead, tr); const ti = b.tAt(best[2]); const I = b.pos(ti); lead.shift([best[0] - I[0], best[1] - I[1], 0]);
  S.lead = lead; S.wing = [[0, 1.4, [160, 260, 40]], [1, 2.8, [-200, 520, 60]], [2, 4.2, [120, 800, 20]]].map(([i, dt, o]) => F.follow(lead, dt, o));
  S.bombs = [[lead, 0], ...S.wing.map((w, i) => [w, [1.4, 2.8, 4.2][i]])].flatMap(([p, dt]) => [-1, 1].map(sx => { const d = F.drop(p, tr + dt, {}); return { d, sx, t: d.tAt(best[2]), tr: tr + dt }; }));
};
S.world = (T) => {
  for (const p of [S.lead, ...S.wing]){ F.obj("F84", p.pos(T), p.q(T)); F.contrail(T, -8, p.pos, p.q, { off: [0, -55, 0], rate: 25, life: 1.0, r0: 6, r1: 30, minR: 8, col: [0.78, 0.76, 0.72], a: 0.2 }); }
  for (const b of S.bombs){ const off = qRot(b.d.q(T), [b.sx * 60, 0, 0]);
    if (T > b.tr && T < b.t) F.obj("MK82", vadd(b.d.pos(T), off), b.d.q(T), { scale: 0.8 }); }
  S.bombs.forEach((b, i) => { const p = vadd(b.d.pos(b.t), [b.sx * 160, 0, 0]); p[2] = F.gz(p[0], p[1]); F.groundHit(T, b.t, p, 750, { wind: [50, 40], rate: 5 }); });
  // light flak from the valley
  F.emit(T, { t0: 0, rate: 4, life: 4, seed: 5, pos: (tb, i, r) => vadd(S.tg, [(r - 0.5) * 6000, ((r * 7.3) % 1 - 0.5) * 6000, F.ft(2500) + ((r * 3.1) % 1) * F.ft(5000)]),
    r0: 40, r1: 130, col: [0.1, 0.09, 0.09], a: 0.75, aF: k => k < 0.04 ? 1 : 0.75 * (1 - k), colF: k => k < 0.04 ? [1, 0.7, 0.3] : [0.1, 0.09, 0.09] });
  F.clouds(S.tg, 40, 240000, S.tg[2] + F.ft(6000), 2800, 41, [1, 1, 1], 0.75);
};
S.shots = [
  // off the wingman's wing: the leader rolls inverted and pulls down toward the valley
  { dur: 2.4, t0: 0.6, t1: 3.0, cam: (T, k) => { const w = S.wing[0], p = w.pos(T), q = w.q(T); return { eye: vadd(p, qRot(q, [-90, -150, 40])), target: vlerp(vadd(p, qRot(q, [0, 900, 0])), S.lead.pos(T), 0.5), up: qRot(q, [0, 0, 1]), fov: 0.72, near: 3 }; },
    title: k => ({ main: "INTERDICTION  ·  1952", sub: "F-84 Thunderjets dive on bridges, rail lines and supply routes.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // in the dive behind the leader: bombs come off, the valley floor rushes up
  { dur: 2.2, t0: 0, t1: 0, cam: (T, k) => F.chase(S.lead, T, vadd([30, -130, 55], F.shake(T * 3, 0.7)), [0, 1500, -420], 0.8) },
  // long lens from the ridge: bombs walk across the valley, the Thunderjets climb away
  { dur: 2.6, t0: 0, t1: 0, cam: (T, k) => { const e = vadd(S.tg, [-5200 + 500 * k, -6600 + 400 * k, F.ft(2700)]); return { eye: e, target: vadd(S.tg, [-900, 0, 300 + 500 * k]), fov: 0.5 }; } },
];
const s0 = S.setup; S.setup = async () => { await s0(); S.shots[1].t0 = S.tr - 1.6; S.shots[1].t1 = S.tr + 0.6; S.shots[2].t0 = S.bombs[0].t - 0.6; S.shots[2].t1 = S.bombs[0].t + 3.6; };
F.scenes.f84 = S; })();
