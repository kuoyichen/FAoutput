// MQ-25: ww2_pt fits the (estimated) level speeds / climb / ceiling; then the landing-feel rule (Kuoyi STANDING RULE
// 2026-12-06) in its SLOW mode: a ~120 kt approach drone keeps its real stall envelope (else the 293 fps catapult cap
// can't get it flying), PLANE[31] = 0.3 x stall.  make.sh runs pt/NAME_env.cjs IN OUT on the built PT.
require('child_process').execFileSync('node', [__dirname + '/../../env_land_feel.cjs', process.argv[2], process.argv[3], 'slow'], { stdio: 'inherit' });
