// node render.cjs <scene> <outdir> [fps] [w] [h] [only-times comma list]
// Top Gun Maverick film: VLA theater (Vladivostok), terrain x3 handled by film.js detail mesh
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [scene, out, fps = 30, W = 1920, H = 1080, only] = process.argv.slice(2);
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1 });
  p.on('console', m => { if (m.type() === 'error' && !/404|Failed to load/.test(m.text())) console.log('ERR', m.text()); });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto(`http://localhost:8765/tools/fa_flight_map.html?map=VLA&def=off&pt=F14&spawn=air&hgt=1`);
  await p.waitForFunction(() => typeof P !== 'undefined' && P.s && TMAP, null, { timeout: 120000 });
  if (process.env.SHOTS) await p.evaluate(v => { window.TGM_SHOTS = v; }, process.env.SHOTS);
  for (const f of ['film.js', 'sc_' + scene + '.js']) await p.addScriptTag({ path: path.join(__dirname, f) });
  const dur = await p.evaluate(s => FILM.setup(s), scene);
  console.log('duration', dur);
  const meta = await p.evaluate(() => { const S = FILM.cur; return { shots: S.order.map((n, i) => ({ n, dur: S.shots[i].dur, t0: S.shots[i].t0, t1: S.shots[i].t1 })),
    ev: { TM: S.TM, TF: S.TF[0], M1: S.m1.tEnd, TK1: S.TK1, W1: S.w1.tg, TA: S.TA, TK2: S.TK2, W2: S.w2.tg } }; });
  fs.writeFileSync(path.join(out, 'meta.json'), JSON.stringify(meta, null, 1));
  const times = only ? only.split(',').map(Number) : Array.from({ length: Math.round(dur * fps) }, (_, i) => i / fps);
  let n = 0; const t0 = Date.now();
  // env FRAMES="a-b,c-d": re-render only those frame numbers (same file names as a full run)
  const keep = process.env.FRAMES ? process.env.FRAMES.split(',').map(r => r.split('-').map(Number)) : null;
  for (const t of times){
    if (keep && !only){ const fi = Math.round(t * fps); if (!keep.some(([a, b]) => fi >= a && fi <= b)){ n++; continue; } }
    await p.evaluate(t => FILM.frame(t), t);
    await p.screenshot({ path: path.join(out, (only ? 't' + t : String(n).padStart(5, '0')) + '.jpg'), type: 'jpeg', quality: 92 });
    n++; if (n % 30 === 0) console.log(n, '/', times.length, ((Date.now() - t0) / n | 0) + ' ms/frame');
  }
  await b.close();
})();
