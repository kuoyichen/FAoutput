(() => { const F = FILM, S = {};
S.setup = async () => { const W = TMAP.w * CELL, H = TMAP.h * CELL, n = 24, out = [];
  for (let j = 0; j < n; j++){ let row = []; for (let i = 0; i < n; i++){ let lo = 1e9, hi = -1e9; for (let a = 0; a < 5; a++) for (let b = 0; b < 5; b++){ const h = terrainH((i + a / 5) * W / n, (j + b / 5) * H / n); lo = Math.min(lo, h); hi = Math.max(hi, h); } row.push(Math.round((hi - lo) / 100)); } out.push(row.join(' ')); }
  console.log('AWsize ' + W + ' ' + H + ' maxH ' + Math.max(...out.join(' ').split(' ').map(Number))); out.forEach((r, j) => console.log('AW' + j + ': ' + r)); };
S.world = T => {}; S.shots = [{ dur: 0.1, t0: 0, t1: 0, cam: T => ({ eye: [0, 0, 5000], target: [100, 100, 4000], fov: 0.6 }) }];
F.scenes.probe = S; })();
