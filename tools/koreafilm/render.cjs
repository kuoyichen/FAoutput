// node render.cjs <scene> <outdir> [fps] [w] [h] [only-times comma list]
// Korean War trailer: same engine as the WW2 trailer (../ww2film/film.js) on FA's Korea theater (NSK).
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const [scene, out, fps = 30, W = 1920, H = 1080, only] = process.argv.slice(2);
const FIELD = { finale: 8 };   // Kimpo
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: +W, height: +H }, deviceScaleFactor: 1 });
  p.on('console', m => { if (m.type() === 'error' && !/404|Failed to load/.test(m.text())) console.log('ERR', m.text()); });
  p.on('pageerror', e => console.log('PAGEERR', e.message));
  await p.goto(`http://localhost:8765/tools/fa_flight_map.html?map=NSK&def=off&pt=SBD&spawn=air${FIELD[scene] != null ? '&field=' + FIELD[scene] : ''}`);
  await p.waitForFunction(() => typeof P !== 'undefined' && P.s && TMAP, null, { timeout: 120000 });
  for (const f of [path.join(__dirname, '../ww2film/film.js'), path.join(__dirname, 'kfilm.js'), path.join(__dirname, 'sc_' + scene + '.js')]) await p.addScriptTag({ path: f });
  const dur = await p.evaluate(s => FILM.setup(s), scene);
  console.log('duration', dur);
  const times = only ? only.split(',').map(Number) : Array.from({ length: Math.round(dur * fps) }, (_, i) => i / fps);
  let n = 0; const t0 = Date.now();
  for (const t of times){
    await p.evaluate(t => FILM.frame(t), t);
    await p.screenshot({ path: path.join(out, (only ? 't' + t : String(n).padStart(5, '0')) + '.jpg'), type: 'jpeg', quality: 92 });
    n++; if (n % 30 === 0) console.log(n, '/', times.length, ((Date.now() - t0) / n | 0) + ' ms/frame');
  }
  await b.close();
})();
