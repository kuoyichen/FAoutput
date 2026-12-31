// C47.PT from the finished repo DC3.PT (Kuoyi 2026-12-31: "建立C-47 使用DC-3 SH，新建C47.PT ... 只改塗裝,
// 讓他的武器是跳傘的飛行員（士兵）28位").  Flight model kept from DC3.PT (same airframe, same R-1830 power class);
// changed: names, shape c47.SH / own shadow c47_s.SH, year 1941, weights of the C-47A, and one new hardpoint:
// 28 x PARA.JT (paratroopers) jumping from the left rear cargo door, PRIMARY (flag bit 0x2 clear) in the internal bay.
// C-47A (Wikipedia "Douglas C-47 Skytrain" specifications): empty 18,135 lb, max take-off 31,000 lb, 28 airborne
// troops, 2 x P&W R-1830-90C 1,200 hp, 224 mph at 10,000 ft, ceiling 26,400 ft.
// usage: node c47_pt.cjs OUT.PT
const fs = require('fs'), path = require('path');
const R = path.join(__dirname, '..', '..', '..');
let t = fs.readFileSync(path.join(R, 'PT', 'DC3.PT'), 'latin1');
const nl = t.includes('\r\n') ? '\r\n' : '\n';
const rep = (a, b) => { if (!t.includes(a)) throw new Error('missing: ' + a); t = t.replace(a, b); };
rep('\tstring "DC-3"', '\tstring "C-47"');
rep('\tstring "Douglas DC-3 (DST)"', '\tstring "Douglas C-47A Skytrain"');
rep('\tstring "DC3.PT"', '\tstring "C47.PT"');
rep('\tstring "dc3.SH"', '\tstring "c47.SH"');
rep('\tstring "dc3_s.SH"', '\tstring "c47_s.SH"');
rep('    dword 1936', '    dword 1941');
rep('    dword 16865', '    dword 18135');                 // empty weight
rep('    dword 25200', '    dword 31000');                 // max weight
// MIL thrust x1.3 (R-1830-92 1,200 hp vs the DST's ~1,000 hp, and the 7,000 lb troop load): takeoff_sim with 28
// troops lifts at 23 s and is at 2,650 ft after 90 s (rule: <= 30 s, >= 2,500 ft); x1.0 gave 31 s / 1,750 ft.
rep('    dword 10498', '    dword 13647');
// hardpoint count (NPC_TYPE byte before "ptr hards") 1 -> 2
rep(`    byte 1${nl}\tptr hards`, `    byte 2${nl}\tptr hards`);
const hp1 = [';-------- hardpoint 1', '    word $1700', '    word -10', '    word 6', '    word -36',
  '    word 0', '    word 0', '    word 0', '    word 0', '\tptr defaultTypeName1', '    byte 70', '    word 28', '    byte 3'].join(nl);
rep(`    byte 1${nl}:env`, `    byte 1${nl}${hp1}${nl}:env`);
rep(`\tstring "VIS340.SEE"${nl}\tend`, `\tstring "VIS340.SEE"${nl}:defaultTypeName1${nl}\tstring "PARA.JT"${nl}\tend`);
fs.writeFileSync(process.argv[2], t, 'latin1');
console.log('wrote', process.argv[2]);
