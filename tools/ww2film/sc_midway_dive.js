// Scene: Midway, SBD Dauntless dive on Akagi (test shot)
(() => {
const F = FILM, S = {}, vlerp = F.vlerp;
const CV_SPD = 50 * FILM.K;            // ft/s (30 kt), carriers steam north
S.sky = [0.62, 0.72, 0.82];
S.setup = async () => {
  await F.load(["SBD", "AKAG", "SORY", "HIRY", "SHOK", "MK82", "ZERO21"]);
  const akag = F.mesh("AKAG").m;
  // deck height: the biggest flat face of the hull
  let best = null, ba = 0; for (const f of akag.flat){ let a = 0; const p = f.pts; for (let i = 0; i < p.length; i++){ const q = p[(i + 1) % p.length]; a += p[i][0] * q[1] - q[0] * p[i][1]; } a = Math.abs(a / 2); if (a > ba){ ba = a; best = f; } }
  S.wz = F.shipZ("AKAG"); S.deck = (best ? best.z : akag.hi[2] * 0.6) + S.wz; S.len = akag.hi[1] - akag.lo[1];
  // lead SBD: level at 12,000 ft heading north, roll-in, 70 deg dive, release at 1,800 ft, pull out
  const base = [{ t: 0, hdg: 0, pitch: 0, roll: 0, spd: 700 }, { t: 2.2, hdg: 0, pitch: 0, roll: 0, spd: 700 },
    { t: 3.6, hdg: 0, pitch: -12, roll: 130, spd: 670 }, { t: 5.4, hdg: 0, pitch: -55, roll: 60, spd: 790 }, { t: 6.6, hdg: 0, pitch: -70, roll: 0, spd: 1000 }, { t: 9, hdg: 0, pitch: -70, roll: 0, spd: 1100 }];
  let lead = F.program(base, [0, 0, 36600], { tail: 40 });
  let tr = 9; while (lead.pos(tr)[2] > 5500) tr += 0.02;
  S.tr = tr;
  lead = F.program([...base, { t: tr, hdg: 0, pitch: -70, roll: 0, spd: 1100 }, { t: tr + 0.6, hdg: 0, pitch: -66, roll: 0, spd: 1080 },
    { t: tr + 3.6, hdg: 0, pitch: 4, roll: 0, spd: 980 }, { t: tr + 6, hdg: 25, pitch: 12, roll: -35, spd: 920 }, { t: tr + 12, hdg: 70, pitch: 8, roll: -20, spd: 880 }], [0, 0, 36600], { tail: 20 });
  S.lead = lead;
  S.bomb = F.drop(lead, tr);
  S.timp = S.bomb.tAt(S.deck); const I = S.bomb.pos(S.timp);
  S.cvAt0 = [I[0], I[1] + 350 - CV_SPD * S.timp, S.wz];          // Akagi centre at T = 0 (bomb lands 120 ft aft of centre)
  S.cv = T => vadd(S.cvAt0, [0, CV_SPD * T, 0]);
  S.hitLocal = vsub(I, S.cv(S.timp));
  S.w2 = F.follow(lead, 3.2, [480, -180, 180]);   S.b2 = F.drop(S.w2, tr + 3.2); S.t2 = S.b2.tAt(0);
  S.w3 = F.follow(lead, 6.0, [-90, 700, 90]);   S.b3 = F.drop(S.w3, tr + 6.0); S.t3 = S.b3.tAt(S.deck); S.hit3 = vsub(S.b3.pos(S.t3), S.cv(S.t3));
  S.others = [["SORY", [-16000, 11000]], ["HIRY", [19000, -8000]], ["SHOK", [-7500, -27000]]].map(([n, o]) => ({ n, o: [o[0], o[1], F.shipZ(n)] }));
};
S.world = (T, shot) => {
  F.clouds(S.cv(0), 60, 200000, 12000, 2000, 3); F.clouds(S.cv(0), 14, 120000, 26000, 3200, 8, [1, 1, 1], 0.6);
  const cv = S.cv(T), up = F.att(0, 0, 0);
  F.obj("AKAG", cv, up);
  F.wake(T, t => vadd(S.cv(t), [0, -S.len * 0.48, 0]), 0, 200, CV_SPD);
  for (const o of S.others){ const p = vadd([cv[0] + o.o[0], cv[1] + o.o[1], o.o[2]], [0, 0, 0]); F.obj(o.n, p, up);
    F.wake(T, t => vadd(S.cv(t), [o.o[0], o.o[1] - 1150, 0]), 0, 170, CV_SPD); }
  // the three Dauntlesses
  for (const [p, t0] of [[S.lead, 0], [S.w2, 3.2], [S.w3, 6.0]]) if (T > t0 - 30) F.obj("SBD", p.pos(T), p.q(T), { prop: F.fidx + Math.round(t0) });
  for (const [b, tr, ti] of [[S.bomb, S.tr, S.timp], [S.b2, S.tr + 3.2, S.t2], [S.b3, S.tr + 6, S.t3]])
    if (T > tr && T < ti) F.obj("MK82", b.pos(T), b.q(T), { scale: 0.8 });
    else if (T <= tr && T > tr - 40) { const p = [S.lead, S.w2, S.w3][[S.tr, S.tr + 3.2, S.tr + 6].indexOf(tr)]; F.obj("MK82", vadd(p.pos(T), qRot(p.q(T), [0, 2, -4])), p.q(T), { scale: 0.8 }); }
  // AA flak bursts around the dive (black puffs that linger)
  F.emit(T, { t0: 4, t1: S.tr + 4, rate: 3.5, life: 7, seed: 2, pos: (tb, i, r) => { const p = S.lead.pos(tb + 1.5); return vadd(p, [(r - 0.5) * 2700, ((r * 7.7) % 1 - 0.5) * 2700, ((r * 3.3) % 1 - 0.5) * 2100]); },
    r0: 70, r1: 200, col: [0.08, 0.07, 0.07], a: 0.8, aF: k => k < 0.04 ? 1 : 0.8 * (1 - k), colF: k => k < 0.04 ? [1, 0.7, 0.3] : [0.08, 0.07, 0.07] });
  // bomb 1: on deck, fire and a growing smoke column that streams aft
  const hit = t => vadd(S.cv(t), S.hitLocal);
  F.blast(T, S.timp, hit, 420, { debris: true });
  if (T > S.timp) F.emit(T, { t0: S.timp + 0.3, rate: 14, life: 14, seed: 9, pos: tb => vadd(hit(tb), [0, 0, 10]), r0: 70, r1: 480, rise: 140, wind: [36, -24], jit: 120,
    colF: k => k < 0.06 ? [1, 0.55, 0.15] : [0.10, 0.09, 0.08], aF: k => k < 0.06 ? 0.9 : 0.7 * (1 - k), add: false });
  if (T > S.timp) F.emit(T, { t0: S.timp + 0.2, rate: 30, life: 1.4, seed: 4, pos: tb => hit(tb), r0: 90, r1: 200, rise: 120, jit: 260, col: [1, 0.5, 0.12], a: 0.9, add: true });
  // bomb 2: near miss, water column
  F.splash(T, S.t2, S.b2.pos(S.t2), 700);
  // bomb 3: forward deck
  const hit3 = t => vadd(S.cv(t), S.hit3);
  F.blast(T, S.t3, hit3, 330, { debris: true });
};
const ease = k => F.smooth(k) * 0.3 + k * 0.7;
S.shots = [
  // 1. over the shoulder of #2: the lead rolls over and drops toward the fleet far below the clouds
  { dur: 3.0, t0: 0.6, t1: 3.9, cam: (T, k) => { const p2 = S.w2.pos(T), q2 = S.w2.q(T), L = S.lead.pos(T);
      return { eye: vadd(vadd(p2, qRot(q2, [-150 + 30 * k, -230 + 40 * k, 45])), F.shake(T, 0.4)), target: vlerp(vlerp(p2, L, 0.55), vadd(L, [0, 200, -400]), F.smooth(k)), fov: 0.85 }; },
    title: k => ({ main: "MIDWAY  ·  4 JUNE 1942", sub: "Dauntless dive bombers find the Japanese carriers", a: Math.min(1, k * 3, (1 - k) * 4) }), fade: k => Math.max(0, 1 - k * 4) },
  // 2. over the shoulder in the dive: Akagi grows in the windscreen, bomb leaves the crutch
  { dur: 3.4, t0: 0, t1: 0, cam: (T, k) => { const c = F.chase(S.lead, T, vadd([30, -66, 22], F.shake(T * 3, 0.6)), [0, 2500, -500], 0.85); return c; } },
  // 3. from the sea beside Akagi: long lens on the bomb falling, impact, the SBD pulling out overhead
  { dur: 3.6, t0: 0, t1: 0, cam: (T, k) => { const cv = S.cv(T), eye = vadd(cv, [6500 - 700 * k, 4200, 2600 - 400 * k]);
      const tgt = vlerp(vadd(S.bomb.pos(Math.min(T, S.timp)), [0, 0, 0]), vadd(cv, [0, -100, 350]), F.smooth(clamp((T - S.timp + 0.6) / 1.2, 0, 1)));
      return { eye: vadd(eye, F.shake(T, 1.2 + (T > S.timp ? 4 * Math.max(0, 1 - (T - S.timp)) : 0))), target: tgt, fov: 0.3 }; } },
];
S.init = () => { S.shots[1].t0 = S.tr - 4.5; S.shots[1].t1 = S.tr + 0.7; S.shots[1].ease = ease; S.shots[2].t0 = S.timp - 1.3; S.shots[2].t1 = S.timp + 3.0; };
const setup0 = S.setup; S.setup = async () => { await setup0(); S.init(); };
F.scenes.midway_dive = S;
})();
