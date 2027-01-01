// 25-27 June 1950: Yak-9s cross the 38th parallel at dawn; an F-80C scores one of the first jet kills
(() => { const F = FILM, S = {}, vlerp = F.vlerp;
S.sky = [0.86, 0.70, 0.56];
S.setup = async () => {
  await F.load(["YAK9", "F80"]);
  F.setSun(0.9, 0.2, 0.28); F.zenith = [0.24, 0.34, 0.55]; F.sunCol = [1, 0.66, 0.35];
  // over the hills north of Kimpo, heading south
  const c = [930000, 1020000]; S.c = c;
  const V = F.kt(280); S.V = V;
  S.alt = p => F.gz(p[0], p[1]);
  S.base = Math.max(F.gz(c[0], c[1]), F.gz(c[0], c[1] - 20000), F.gz(c[0], c[1] - 40000)) + F.ft(900);
  S.yak = [0, 1, 2].map(i => { const o = [[0, 0, 0], [260, -220, 30], [-280, -260, -20]][i];
    return T => [c[0] + o[0] + Math.sin(T * 0.6 + i) * 30, c[1] + o[1] - V * T, S.base + o[2] + Math.sin(T * 0.8 + i * 2) * 25 - (i === 0 && T > 7.0 ? 90 * (T - 7.0) ** 2 : 0)]; });
  // F-80 overtakes from behind (north) on Yak 1 and fires
  const VJ = F.kt(480);
  S.f80 = T => { const y = S.yak[0](T); const d = Math.max(420, 2600 - 620 * (T - 3.6)); return [y[0] - 20 + Math.sin(T) * 10, y[1] + d, y[2] + 70 + Math.max(0, d - 400) * 0.08]; };
};
S.world = (T) => {
  for (let i = 0; i < 3; i++){ const p = S.yak[i]; F.obj("YAK9", p(T), F.pathQ(p, T, i === 0 && T > 7.0 ? 70 : null), { prop: F.fidx + i }); }
  if (T > 3){ F.obj("F80", S.f80(T), F.pathQ(S.f80, T, 0));
    F.contrail(T, 2.5, S.f80, t => F.pathQ(S.f80, t, 0), { off: [0, -55, 0], rate: 25, life: 1.2, r0: 6, r1: 30, minR: 8, col: [0.75, 0.72, 0.68], a: 0.18 });
    for (const x of [-6, 6]) F.guns(T, 6.3, 7.1, t => vadd(S.f80(t), qRot(F.pathQ(S.f80, t, 0), [x, 60, 0])), t => vsub(S.yak[0](t + 0.15), S.f80(t)), { rate: 26, flash: 9 }); }
  if (T > 6.6){ for (let i = 0; i < 5; i++){ const tb = 6.6 + i * 0.1; if (T > tb && T < tb + 0.18) F.puff(vadd(S.yak[0](T), [(i % 3 - 1) * 20, 0, 8]), 22, [1, 0.8, 0.4], 0.9, true); }
    F.trail(T, 6.75, t => S.yak[0](t), { rate: 40, life: 3, r0: 10, r1: 70, fire: true }); }
  F.clouds([S.c[0], S.c[1] - 30000], 40, 250000, F.ft(5500), 2400, 21, [1, 0.86, 0.76], 0.7);
};
S.shots = [
  // long lens low over the ridges: three Yaks thunder south out of the sunrise
  { dur: 2.6, t0: 0, t1: 2.6, cam: (T, k) => { const y = S.yak[0](T); const ex = S.c[0] + 1400 - 300 * k, ey = S.c[1] - S.V * 3.5; return { eye: [ex, ey, S.base - F.ft(120)], target: vadd(y, [0, 0, -260]), fov: 0.34 }; },
    title: k => ({ main: "KOREA  ·  25 JUNE 1950", sub: "At dawn, North Korean forces cross the 38th parallel.", a: Math.min(1, (k - 0.1) * 4, (1 - k) * 5) }),
    fade: k => Math.max(0, 1 - k * 3.5) },
  // tucked in beside the leader: prop blur, the hills racing below
  { dur: 2.1, t0: 2.6, t1: 4.6, cam: (T, k) => { const y = S.yak[0], q = F.pathQ(y, T, null); return { eye: vadd(y(T), qRot(q, [70 - 15 * k, 40 - 40 * k, 12])), target: vadd(y(T), qRot(q, [0, 20, 0])), up: [0, 0, 1], fov: 0.8, near: 3 }; } },
  // over the F-80's shoulder: it closes from behind, guns, the Yak bursts into flame and rolls away
  { dur: 2.8667, t0: 4.9, t1: 7.7, cam: (T, k) => { const p = S.f80(T), q = F.pathQ(S.f80, T, 0); return { eye: vadd(vadd(p, qRot(q, [55, -150, 40])), F.shake(T * 3, T > 6.3 && T < 7.1 ? 1.6 : 0.4)), target: vlerp(vadd(p, qRot(q, [0, 500, 0])), S.yak[0](T), 0.8), fov: 0.62, near: 3 }; },
    title: k => ({ main: "27 JUNE 1950", sub: "F-80C Shooting Stars score the first U.S. jet kills of the war.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
];
F.scenes.invasion = S; })();
