// Finale: 27 July 1953, armistice. Sabres come home to Kimpo at sunset, end card
(() => { const F = FILM, S = {}, K = F.K, vlerp = F.vlerp;
S.sky = [0.92, 0.60, 0.40];
S.setup = async () => {
  await F.load(["F86F"]);
  F.setSun(-0.97, 0.15, 0.07); F.zenith = [0.22, 0.24, 0.42]; F.sunCol = [1, 0.5, 0.2]; F.drawWorld = true;
  const fd = F.field(8); let rw = null, bd = 1e12;
  for (const o of world.objs){ if (!/RNWY|RUNWAY/.test(o.s.name)) continue; const d = Math.hypot(o.pos[0] - fd.x, o.pos[1] - fd.y); if (d < bd){ bd = d; rw = o; } }
  S.rw = rw ? rw.pos : [fd.x, fd.y, 0]; S.rlen = rw ? rw.mesh.hi[1] - rw.mesh.lo[1] : 6000;
  try { updLocalAtlas(S.rw[0], S.rw[1], true); } catch(e){}
  S.g = groundAt(S.rw[0], S.rw[1] - S.rlen * 0.3).h; S.gh = F.gearH("F86F");
  const Vapp = F.kt(140); S.td = 5.0; const tdY = S.rw[1] - S.rlen * 0.3;
  // two Sabres, lead and wingman 0.9 s behind and offset; 3 deg glide, flare, touch down, roll out
  S.mk = (dt0, dx) => T => { const t = T - dt0, z0 = S.g + S.gh, d = t - S.td;
    if (d < 0) return [S.rw[0] + dx * Math.min(1, -d / 3), tdY + Vapp * d, z0 + Math.max(0, -d) * Vapp * Math.tan(3 * Math.PI / 180) * (1 - Math.exp(d * 1.5) * 0.6)];
    return [S.rw[0], tdY + Vapp * d - 0.5 * 25 * K * d * d, z0]; };
  S.a = S.mk(0, 0); S.b = S.mk(1.1, 120);
};
S.world = (T) => {
  for (const [p, dt0] of [[S.a, 0], [S.b, 1.1]]){ const d = T - dt0 - S.td, pitch = d < -1.2 ? 2 : d < 0 ? 2 + 6 * (1 + d / 1.2) : Math.max(0, 8 - d * 4);
    F.obj("F86F", p(T), F.att(0, pitch, d < -2 ? Math.sin(T * 0.9 + dt0) * 2 : 0), { gear: true });
    if (d > 0 && d < 0.6) for (const x of [-40, 40]) F.puff(vadd(p(T), [x, -20, -S.gh + 6]), 30 + d * 100, [0.75, 0.72, 0.68], 0.5 * (1 - d / 0.6)); }
  F.clouds([S.rw[0] - 40000, S.rw[1]], 50, 300000, F.ft(4000), 3200, 91, [1, 0.7, 0.5], 0.75);
};
S.shots = [
  // long lens against the setting sun: the pair on final
  { dur: 3.4, t0: -1.0, t1: 2.4, cam: (T, k) => ({ eye: vadd(S.a(T), [-2600 + 400 * k, 1800, -60]), target: vadd(S.a(T), [-100, -200, 30]), fov: 0.28 }),
    title: k => ({ main: "27 JULY 1953  ·  ARMISTICE", sub: "After three years, the guns fall silent near the 38th parallel.", a: Math.min(1, k * 3, (1 - k) * 4) }) },
  // beside the runway at Kimpo: wheels touch, a puff of smoke
  { dur: 3.4667, t0: 0, t1: 0, cam: (T, k) => ({ eye: [S.rw[0] - 260, S.rw[1] - S.rlen * 0.3 + 420, S.g + 25], target: vadd(S.a(T), [0, 0, 20]), fov: 0.5, near: 3 }) },
  // end card over the darkening field
  { dur: 6.5, t0: 0, t1: 0, cam: (T, k) => ({ eye: [S.rw[0] - 260, S.rw[1] - S.rlen * 0.3 + 420, S.g + 25], target: vadd(S.b(T), [0, 0, 20]), fov: 0.5, near: 3 }),
    card: k => ({ main: "FIGHTERS ANTHOLOGY : KOREAN WAR", sub: "F-86F Sabre  ·  MiG-15bis  ·  F-80C  ·  F-84E  ·  F9F Panther  ·  F4U  ·  B-29  ·  Yak-9", sub2: "fashion-hawke.vercel.app", a: Math.min(1, k * 3), bg: Math.min(0.85, k * 2.5), size: 0.062 }) },
];
const s0 = S.setup; S.setup = async () => { await s0(); S.shots[1].t0 = S.td - 1.3; S.shots[1].t1 = S.td + 2.15; S.shots[2].t0 = S.td + 2.15; S.shots[2].t1 = S.td + 6; };
F.scenes.finale = S; })();
