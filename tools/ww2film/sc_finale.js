// Finale: sunset over England, a battered B-17 comes home and lands, end card
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.92, 0.60, 0.40];
S.setup = async () => {
  await F.load(["B17", "P51D"]);
  SUN[0] = -0.2; SUN[1] = 0.97; SUN[2] = 0.07; const l = Math.hypot(...SUN); for (let i = 0; i < 3; i++) SUN[i] /= l;   // low in the north-west, ahead of the landing
  F.zenith = [0.22, 0.24, 0.42]; F.sunCol = [1, 0.5, 0.2]; F.drawWorld = true; try { updLocalAtlas(274623, 1428430, true); } catch(e){}
  const rw = world.objs.find(o => o.s.name === "RNWY5") || { pos: [274623, 1428430, 0], mesh: { lo: [0, -3000, 0], hi: [0, 3000, 0] } };
  S.rw = rw.pos; S.rlen = rw.mesh.hi[1] - rw.mesh.lo[1];
  S.g = groundAt(S.rw[0], S.rw[1]).h; S.gh = F.gearH("B17");
  const Vapp = 110 * 1.69 * K;    // 110 kt approach
  S.td = 5.0; const tdY = S.rw[1] - S.rlen * 0.32;
  // straight in from the south, 3 deg glide, flare, touch down at S.td, roll out decelerating
  S.b = T => { const z0 = S.g + S.gh, dt = T - S.td;
    if (dt < 0) return [S.rw[0], tdY + Vapp * dt, z0 + Math.max(0, -dt) * Vapp * Math.tan(3 * Math.PI / 180) * (1 - Math.exp(dt * 1.2) * 0.6)];
    return [S.rw[0], tdY + Vapp * dt - 0.5 * 55 * K * dt * dt * (dt < 4 ? 1 : 0), z0]; };
  S.p = T => vadd(S.b(T), [500 + (T > 2 ? (T - 2) * 400 : 0), -200 + (T > 2 ? (T - 2) * 300 : 0), 260 + (T > 2 ? (T - 2) ** 2 * 120 : 0)]);
};
S.world = (T) => {
  const dt = T - S.td, pitch = dt < -1.5 ? -1 : dt < 0 ? -1 + 5 * (1 + dt / 1.5) : Math.max(0, 4 - dt * 2);
  F.obj("B17", S.b(T), F.att(0, pitch, dt < -2 ? Math.sin(T * 0.9) * 2 : 0), { gear: true, prop: F.fidx });
  F.trail(T, -10, t => vadd(S.b(t), [-330, -60, 20]), { rate: 20, life: 3, r0: 10, r1: 55, col: [0.18, 0.17, 0.16], a: 0.28 });   // dead #1 engine smoking
  F.obj("P51D", S.p(T), F.pathQ(S.p, T, null), { prop: F.fidx + 3 });
  if (dt > 0 && dt < 0.6) for (const x of [-140, 140]) F.puff(vadd(S.b(T), [x, -30, -S.gh + 10]), 60 + dt * 200, [0.75, 0.72, 0.68], 0.5 * (1 - dt / 0.6));   // tyre smoke
  F.clouds([S.rw[0], S.rw[1] + 60000], 50, 300000, 2600 * K, 3200, 91, [1, 0.7, 0.5], 0.75);
};
S.shots = [
  // long lens: the B-17 and its Mustang escort against the setting sun
  { dur: 3.0, t0: -6, t1: -2.5, cam: (T, k) => ({ eye: vadd(S.b(T), [-700 + 250 * k, -2300, -140]), target: vadd(S.b(T), [0, 300, 90]), fov: 0.45 }),
    title: k => ({ main: "COMING HOME", sub: "Memphis Belle and her crew completed 25 missions.", a: Math.min(1, k * 3, (1 - k) * 4) }) },
  // beside the runway: wheels touch, a puff of smoke, she rolls past
  { dur: 3.2, t0: S => 0, t1: 0, cam: (T, k) => ({ eye: [S.rw[0] + 900, S.rw[1] - S.rlen * 0.32 + 1100, S.g + 70], target: vadd(S.b(T), [0, 0, 60]), fov: 0.55, near: 4 }) },
  // end card over the darkening field
  { dur: 4.4, t0: 0, t1: 0, cam: (T, k) => ({ eye: [S.rw[0] + 900, S.rw[1] - S.rlen * 0.32 + 1100, S.g + 70], target: vadd(S.b(T), [0, 0, 60]), fov: 0.55, near: 4 }),
    card: k => ({ main: "FIGHTERS ANTHOLOGY : WW2 PACK", sub: "58 aircraft  ·  14 carriers  ·  submarine  ·  torpedoes  ·  sinking ships", sub2: "fashion-hawke.vercel.app", a: Math.min(1, k * 3), bg: Math.min(0.85, k * 2.5), size: 0.065 }) },
];
const s0 = S.setup; S.setup = async () => { await s0(); S.shots[1].t0 = S.td - 1.6; S.shots[1].t1 = S.td + 2.4; S.shots[2].t0 = S.td + 2.4; S.shots[2].t1 = S.td + 5; };
F.scenes.finale = S; })();
