// 2 s black opening card
(() => { const F = FILM, S = {};
S.setup = async () => {};
S.world = () => {};
S.shots = [{ dur: 2.0, t0: 0, t1: 0, cam: () => ({ eye: [0, 0, 5000], target: [0, 100, 5000], fov: 1 }),
  card: k => ({ main: "Fighters Anthology : Korean War", a: Math.min(1, k * 4, (1 - k) * 5), size: 0.075 }) }];
F.scenes.title = S; })();
