// Eighth Air Force over France, 1943: the B-17 box, flak, Fw 190 head-on, Mustangs vs 109s
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.72, 0.78, 0.86];
S.setup = async () => {
  await F.load(["B17", "FW190A", "P51D", "BF109G"]);
  F.zenith = [0.18, 0.32, 0.62];
  const Z = 22000 * K, V = 200 * 1.69 * K; S.V = V; S.Z = Z;
  S.c0 = [430000, 1100000, Z];
  S.box = []; for (let i = 0; i < 9; i++){ const row = Math.floor(i / 3), col = i % 3 - 1; S.box.push([col * 520 - row * 150, -row * 700 - Math.abs(col) * 350, -row * 160 + (col === 1 ? -120 : col === -1 ? 120 : 0)]); }
  S.b = i => T => vadd(S.c0, vadd([V * T, 0, 0], vadd([S.box[i][1] * -1 * 0 + S.box[i][0] * 0, 0, 0], [S.box[i][1], -S.box[i][0], S.box[i][2] + Math.sin(T * 0.7 + i) * 12])));
  S.q0 = F.att(90, 0, 0);
  // Fw 190s head-on through the box (from the east), firing
  S.fw = [0, 1, 2].map(i => T => vadd(S.c0, [V * T + 2600 - 2900 * (T - 5.4), (i - 1) * 300 + 40, 60 + i * 40 - (T - 5.4) * 40]));
  // P-51 dropping tanks and diving on a Bf 109
  S.p51 = T => vadd(S.c0, [V * T + 600 + 1500 * (T - 7.5), 2600 + 300 * (T - 7.5), 2200 - 2000 * Math.max(0, T - 7.9) ** 1.4]);
  S.me = T => vadd(S.c0, [V * T + 2600 + 1200 * (T - 7.5), 3100 + 150 * (T - 7.5), 400 - 1900 * Math.max(0, T - 7.9) ** 1.4 - (T > 9.2 ? 300 * (T - 9.2) ** 2 : 0)]);
};
S.world = (T) => {
  for (let i = 0; i < 9; i++){ const p = S.b(i), q = qMul(S.q0, F.att(0, 0, Math.sin(T * 0.6 + i) * 2));
    F.obj("B17", p(T), q, { prop: F.fidx + i });
    for (const x of [-210, 210]) F.trail(T, -14, t => vadd(p(t), [-120, x * 1, 0]), { rate: 12, life: 8, r0: 55, r1: 210, rise: 0, col: [0.97, 0.97, 0.99], a: 0.32, seed: i * 2 + x }); }
  // a hit bomber trailing fire from #2 engine
  F.trail(T, 5.9, t => vadd(S.b(4)(t), [-40, -230, 10]), { rate: 30, life: 3, r0: 14, r1: 80, fire: true });
  // flak: black bursts through the whole box
  F.emit(T, { t0: -6, rate: 9, life: 7, seed: 8, pos: (tb, i, r) => vadd(S.b(4)(tb + 1), [(r - 0.5) * 7000, ((r * 7.7) % 1 - 0.5) * 6000, ((r * 3.3) % 1 - 0.5) * 2200]),
    r0: 90, r1: 300, col: [0.07, 0.06, 0.06], a: 0.85, aF: k => k < 0.03 ? 1 : 0.85 * (1 - k), colF: k => k < 0.03 ? [1, 0.7, 0.3] : [0.07, 0.06, 0.06] });
  if (T > 4 && T < 7.6) for (let i = 0; i < 3; i++){ const p = S.fw[i]; F.obj("FW190A", p(T), F.pathQ(p, T, 20 * (i - 1)), { prop: F.fidx + i });
    F.guns(T, 5.2 + i * 0.1, 6.0 + i * 0.1, t => p(t), t => [-1, 0.02 * (1 - i), 0.03], { rate: 16, flash: 12 }); }
  if (T > 6.5){ F.obj("P51D", S.p51(T), F.pathQ(S.p51, T, null), { prop: F.fidx + 5 }); F.obj("BF109G", S.me(T), F.pathQ(S.me, T, null), { prop: F.fidx + 6 });
    F.guns(T, 8.4, 9.2, t => S.p51(t), t => vsub(S.me(t + 0.2), S.p51(t)), { rate: 22, flash: 10 });
    if (T > 9.0) F.trail(T, 9.0, S.me, { rate: 35, life: 3, r0: 14, r1: 80, fire: true }); }
  F.clouds(vadd(S.c0, [8000, 0, 0]), 60, 280000, 5200 * K, 4000, 71, [1, 1, 1], 0.8);
};
S.shots = [
  // wide from above and beside: the box pulls contrails over France
  { dur: 3.0, t0: 0, t1: 3.0, cam: (T, k) => { const c = S.b(4)(T); return { eye: vadd(c, [-1200 + 900 * k, -3000 + 400 * k, 1100 - 200 * k]), target: vadd(c, [300, 0, -200]), fov: 0.7 }; },
    title: k => ({ main: "EIGHTH AIR FORCE  ·  1943", sub: "Daylight over Europe. The bombers had to fight their way to the target.", a: Math.min(1, k * 4, (1 - k) * 4) }) },
  // beside a waist gun: flak bursts close, the airframe shudders
  { dur: 2.4, t0: 3.0, t1: 5.4, cam: (T, k) => { const c = S.b(2)(T); return { eye: vadd(vadd(c, [-260 + 60 * k, 230, 40]), F.shake(T * 4, 2.5)), target: vadd(c, [500, -900, -40]), fov: 0.8, near: 4 }; } },
  // from the lead bomber's nose: Fw 190s come head-on, guns flashing, and flash past
  { dur: 2.2, t0: 5.0, t1: 6.5, cam: (T, k) => { const c = S.b(1)(T); return { eye: vadd(vadd(c, [260, 0, 30]), F.shake(T * 5, 1.5)), target: vadd(c, [3000, 0, 60]), fov: 0.55, near: 4 }; } },
  // a Mustang rolls in on a 109 below the bombers: hits, smoke, the 109 goes down
  { dur: 2.6, t0: 7.6, t1: 10.0, cam: (T, k) => { const p = S.p51(T), q = F.pathQ(S.p51, T, null); return { eye: vadd(p, qRot(q, [30, -170, 40])), target: vlerp(vadd(p, qRot(q, [0, 800, 0])), S.me(T), 0.6), up: qRot(q, [0, 0, 1]), fov: 0.7, near: 4 }; } },
];
F.scenes.europe = S; })();
