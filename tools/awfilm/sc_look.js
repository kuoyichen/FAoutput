(() => { const F = FILM, S = {};
S.sky = [0.86, 0.80, 0.70];
S.setup = async () => { S.c = [Number(location.hash.slice(1).split(',')[0] || 958000), Number(location.hash.slice(1).split(',')[1] || 512000)]; };
S.world = T => {};
S.shots = [0, 90, 180, 270].map(h => ({ dur: 1, t0: 0, t1: 0, cam: T => { const g = terrainH(S.c[0], S.c[1]); const d = F.dirOf(h, -8); return { eye: [S.c[0], S.c[1], g + 1500], target: [S.c[0] + d[0] * 1000, S.c[1] + d[1] * 1000, g + 1500 + d[2] * 1000], fov: 1.0 }; } }));
F.scenes.look = S; })();
