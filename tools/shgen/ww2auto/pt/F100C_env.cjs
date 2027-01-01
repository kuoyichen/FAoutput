// F-100C: ww2_pt fits the real level speeds / climb / ceiling; then the jet landing-feel rule (Kuoyi STANDING RULE
// 2026-12-06): 1G 0 ft minimum 287 fps (170 kt touchdown), PLANE[31] = 371 - that (sink from 220 kt).
// make.sh runs pt/NAME_env.cjs IN OUT on the built PT.
require('child_process').execFileSync('node', [__dirname + '/../../env_land_feel.cjs', process.argv[2], process.argv[3]], { stdio: 'inherit' });
