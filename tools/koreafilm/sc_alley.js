// MiG Alley, 1951-53: F-86 Sabres hunt MiG-15s along the Yalu at 40,000 ft
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.62, 0.72, 0.88];
const TIP = [57, -31, -2];
S.setup = async () => {
  await F.load(["F86F", "MIG15"]);
  F.setSun(-0.5, 0.3, 0.55); F.zenith = [0.05, 0.14, 0.42];
  const Z = F.ft(38000), V = F.kt(520); S.Z = Z; S.V = V;
  const s = F.field(0); S.c0 = [s.x - 60000, s.y + 120000, Z];     // up north, toward the Yalu
  // four Sabres in fluid four heading north-east; the lead breaks right at T 3.4
  S.lead = F.program([{ t: 0, hdg: 40, pitch: 0, roll: 0, spd: V }, { t: 3.2, hdg: 40, pitch: 0, roll: 0, spd: V }, { t: 3.9, hdg: 55, pitch: 2, roll: 72, spd: V }, { t: 6.0, hdg: 150, pitch: -4, roll: 76, spd: V * 0.95 },
    { t: 7.0, hdg: 175, pitch: -6, roll: 20, spd: V * 0.98 }, { t: 12, hdg: 180, pitch: -8, roll: 0, spd: V }], S.c0, { tail: 30 });
  S.wing = [[-420, -380, 20], [520, -520, -40], [900, -900, -10]].map((o, i) => F.follow(S.lead, 0.0, o));
  // the MiG: crosses ahead, the lead slides in behind it (MiG = lead path 0.55 s ahead, offset) and it jinks
  S.mig = T => vadd(S.lead.pos(T + 0.55), [Math.sin(T * 2.1) * 60, 0, 40 + Math.sin(T * 1.7) * 30 - (T > 9.2 ? 220 * (T - 9.2) ** 2 : 0)]);
  S.migQ = T => T > 9.2 ? qMul(F.pathQ(S.mig, T, 0), F.att(0, 0, (T - 9.2) * 260)) : F.pathQ(S.mig, T, null);
};
S.world = (T) => {
  const lq = t => S.lead.q(t);
  F.obj("F86F", S.lead.pos(T), lq(T));
  F.contrail(T, -12, S.lead.pos, lq, { off: [0, -58, 0], rate: 30, life: 6, r0: 6, r1: 80, a: 0.55 });
  F.vapor(T, 3.6, 6.4, S.lead.pos, lq, TIP);
  if (T < 6.5) S.wing.forEach((w, i) => { F.obj("F86F", w.pos(T), w.q(T)); F.contrail(T, -12, w.pos, w.q, { off: [0, -58, 0], rate: 25, life: 6, r0: 6, r1: 80, a: 0.5, seed: 9 + i }); });
  if (T > 5.0){ F.obj("MIG15", S.mig(T), S.migQ(T)); F.contrail(T, 4.0, S.mig, t => F.pathQ(S.mig, t, 0), { off: [0, -55, 0], rate: 25, life: 5, r0: 6, r1: 70, a: 0.5, seed: 33 }); }
  // six .50s
  for (const x of [-14, 14]) F.guns(T, 7.6, 9.0, t => vadd(S.lead.pos(t), qRot(lq(t), [x, 70, 4])), t => vsub(S.mig(t + 0.1), S.lead.pos(t)), { rate: 30, flash: 8 });
  if (T > 8.1){ for (let i = 0; i < 9; i++){ const tb = 8.1 + i * 0.12; if (T > tb && T < tb + 0.15) F.puff(vadd(S.mig(T), [(i % 3 - 1) * 18, (i % 2) * 20, 10]), 20, [1, 0.85, 0.5], 0.9, true); }
    F.trail(T, 8.4, S.mig, { rate: 70, life: 3.5, r0: 30, r1: 150, fire: T > 9.0, col: [0.2, 0.19, 0.18] }); }
  F.blast(T, 9.2, () => S.mig(9.2), 120);
  F.clouds(vadd(S.c0, [0, 30000, -S.Z]), 70, 360000, F.ft(9000), 4200, 13, [1, 1, 1], 0.8);
};
S.shots = [
  // from above and behind: four Sabres pull contrails across the deep blue, the Yalu far below
  { dur: 3.3667, t0: 0, t1: 3.36, cam: (T, k) => { const p = S.lead.pos(T); return { eye: vadd(p, [-750 + 250 * k, -1200 + 350 * k, 330]), target: vadd(p, [550, 500, -80]), fov: 0.62 }; },
    title: k => ({ main: "MiG ALLEY  ·  1951", sub: "F-86 Sabres hunt MiGs along the Yalu River at 40,000 ft.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // close beside the leader: "break right!", wingtip vapour as he hauls into the turn
  { dur: 2.0667, t0: 3.1, t1: 5.17, cam: (T, k) => { const p = S.lead.pos(T), q = S.lead.q(T); return { eye: vadd(p, qRot(q, [-160, 120, 50])), target: vadd(p, qRot(q, [0, -20, 0])), up: qRot(q, [0, 0, 1]), fov: 0.75, near: 3 }; } },
  // over the Sabre's shoulder: the MiG ahead jinks, the .50s walk onto it, it smokes
  { dur: 3.2, t0: 6.2, t1: 9.4, cam: (T, k) => { const p = S.lead.pos(T), q = S.lead.q(T); return { eye: vadd(vadd(p, qRot(q, [22, -120, 34])), F.shake(T * 3, T > 7.6 && T < 9 ? 1.5 : 0.4)), target: vlerp(vadd(p, qRot(q, [0, 600, 0])), S.mig(T), 0.65), up: qRot(q, [0, 0, 1]), fov: 0.6, near: 3 }; } },
  // long lens from the side: the MiG rolls over trailing fire and falls toward the clouds
  { dur: 2.4, t0: 9.0, t1: 11.4, cam: (T, k) => { const m = S.mig(T); return { eye: vadd(S.mig(9.0), [-3800, -1500, 400 - 900 * k]), target: m, fov: 0.32 }; } },
  // the Sabre pulls up through the frame toward the sun
  { dur: 1.7, t0: 9.6, t1: 11.3, cam: (T, k) => { const p = S.lead.pos(T); return { eye: vadd(p, [300, -900 + 600 * k, -260]), target: vadd(p, [0, 400, 120]), fov: 0.7 }; } },
];
F.scenes.alley = S; })();
