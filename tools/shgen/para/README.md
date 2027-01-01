# C-47 Skytrain paratrooper transport (C47) + paratrooper "weapon" (PARA)

Kuoyi 2026-12-31: "建立C-47 使用DC-3 SH，新建C47.PT 建立 C47.SH _C47.PIC 只改塗裝，讓他的武器是跳傘的飛行員（士兵）28位".

| file | made by |
|---|---|
| `SH/C47.SH` | repo `SH/DC3.SH` byte for byte, only the texture name `_DC3.PIC` -> `_C47.PIC` |
| `PIC/_C47.PIC` | `python3 tools/shgen/ww2auto/ww2auto.py tools/shgen/ww2auto/specs/C47.py OUT` (DC3 spec geometry, C-47 paint; same planar layout as `_DC3.PIC`, KS 2.87, 1011 rows) |
| `SH/C47_S.SH` | `ww2auto/shadow_sh.py SH/C47.SH SH/C47_S.SH` |
| `SH/C47_A..D.SH`, `PIC/_C47W.PIC` | `WOUT=/tmp/ww2wreck bash ww2auto/wreck_all.sh C47` |
| `PT/C47.PT` | `node c47_pt.cjs PT/C47.PT` (DC3.PT + names / shape / shadow, C-47A weights, MIL thrust x1.3, hardpoint 1 = 28 x PARA.JT) |
| `SH/PARA.SH` | `python3 para_eject.py SH/EJECT.SH SH/PARA.SH`: FA factory ejected pilot (EJECT.SH, textures _EJECTC.PIC) locked to the open-chute pose (10 `_PLstate`/`_PLdead` branches fixed, 20 bytes). Kuoyi wanted the stock FA parachutist, not a new model. |
| `JT/PARA.JT` | `node para_jt.cjs JT/PARA.JT` (from MK82.JT) |

Livery (Kuoyi's C-47 3-view + texture sheet): olive drab 94 upper/sides, neutral grey 154 under, 5 D-Day invasion
stripes on both wings (13.5-24 ft out) and round the rear fuselage (s 40-49.5 ft), 1943 star-and-bar with dark blue
surround (fuselage sides on the stripes; wings upper left / lower right as in the 3-view), light grey "J8" and fin "B",
six cabin windows, cargo door outline on the left.

## How the paratroopers fall (FA.EXE _PROJProc 0x4C11B0, no EXE patch)
- Phase (0x4C1170): age = clock 0x5528C8 - launch time (quarter seconds). age < ignition -> 0, age >= fuelTime -> 2
  (burnt out), else 1 (powered). PARA: ignition 0, fuelTime 0 -> phase 2 at once.
- PROJ flag 0x4 "gravity drop when unpowered" (phases 0 and 2): fall speed +32 ft/s per s, CAPPED at 0x5000 = 80 ft/s
  (0x4C14E4..0x4C1511). Flag 0x8 starts the fall at 32 ft/s. This 80 ft/s cap is the slowest sink a JT can get.
- Flag 0x40: goal speed in phase 2 = finalSpd (PROJ 46) -> the soldier slows from the plane's speed with the decel rate.
- Removal (PROJ 49) in quarter seconds (0x4C1215): 400 = 100 s, enough for an 8,000 ft jump.
- No free-fall arc (0x10, the bomb arc) and no damage bits: lands with the small gun puff (explosions 15 / 17).

## PARA_3: landing turns the paratrooper into FA's running man (SH x86 only, no EXE patch)
`python3 para_eject.py SH/EJECT.SH /tmp/P.SH && python3 para_land.py /tmp/P.SH SH/PARA.SH`.
The first F0 of the SH (runs every draw) calls a 288-byte sub inserted before the signature:
- drawn object = `[0x553848 + word[0x580BEC]*4]`; skip if age `word[0x5528C8] - word[obj+0xE8]` >= 1000 qs (already done).
- ground/deck height = `0x4ABAB0(0, 0, &obj.pos, 0, 0, 3)` (uncached downward sweep, stdcall).
- AGL (origin, feet 11 ft lower) <= 30 ft: `0x47CEB0([0x4EB608], "runner.NT", side obj+9, &spawn, &goal, life 15..24)`
  = the stock spawner behind 0x47D0F0 (crew running from a destroyed vehicle, 0x474620). Goal = +-100 ft random.
  0x47CEB0 pushes/pops the current-object copy itself (0x4629E0 / 0x462A20), so it is safe outside the sim loop.
- then `word[obj+0xE8] = clock - 2000`: next frame `_PROJProc` sees age > removal (0x4C1215) and takes the quiet
  expiry path 0x4C15D0 (damage 0 -> no area blast) instead of the ground-hit explosion.
- Guard: runs only when 0x4ABAB0 / 0x47CEB0 start with FA.EXE's bytes (web viewers skip it). Checked on repo FA.EXE
  and Rev r18 (same bytes). Limits: only paratroopers being drawn (on screen, in range) turn into runners.

## PARA_4 (current): no runner, landing blast removed
Kuoyi 2026-12-31: with PARA_3 the cockpit view broke as soon as a paratrooper landed (0x47CEB0 is a sim-side spawner:
it also writes the current/player object, e.g. [obj(0x4F6FBC)]+0x74, and must not run inside the draw loop).
`python3 para_eject.py SH/EJECT.SH /tmp/P.SH && python3 para_land.py --quiet /tmp/P.SH SH/PARA.SH` keeps only the
quiet expiry: at AGL <= 30 ft the drawn paratrooper's launch time is aged so _PROJProc removes it without exploding.
Paratroopers that are not drawn still land with the small puff (nobody sees it).
