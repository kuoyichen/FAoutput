// node render.cjs <scene> <outdir> [fps] [w] [h] [only-times comma list] [map]
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [scene, out, fps = 30, W = 1920, H = 1080, only, map = 'EGY'] = process.argv.slice(2);
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1 });
  p.on('console', m => { if (m.type() === 'error' && !/404|Failed to load/.test(m.text())) console.log('ERR', m.text()); else if (m.type() === 'log' && /^AW/.test(m.text())) console.log(m.text()); });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto(`http://localhost:8765/tools/fa_flight_map.html?map=${map}&def=off&pt=SBD&spawn=air&hgt=${process.env.HGT || 4}`);
  await p.waitForFunction(() => typeof P !== 'undefined' && P.s && TMAP, null, { timeout: 180000 });
  for (const f of ['film.js', 'sc_' + scene + '.js']) await p.addScriptTag({ path: path.join(__dirname, f) });
  const dur = await p.evaluate(s => FILM.setup(s), scene);
  console.log('duration', dur);
  const N = Math.round(dur * fps), f0 = +(process.env.FR0 || 0), f1 = Math.min(N, +(process.env.FR1 || N));
  const times = only && only !== '-' ? only.split(',').map(Number) : Array.from({ length: f1 - f0 }, (_, i) => (i + f0) / fps);
  let n = 0; const t0 = Date.now(); const base = only && only !== '-' ? 0 : f0;
  for (const t of times){
    await p.evaluate(t => FILM.frame(t), t);
    await p.screenshot({ path: path.join(out, (only && only !== '-' ? 't' + t : String(n + base).padStart(5, '0')) + '.jpg'), type: 'jpeg', quality: 92 });
    n++; if (n % 60 === 0) console.log(n, '/', times.length, ((Date.now() - t0) / n | 0) + ' ms/frame');
  }
  await b.close();
})();
