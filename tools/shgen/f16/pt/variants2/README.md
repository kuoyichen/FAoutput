# F-16 variants 2 (Kuoyi 2026-12-30, F16VAR2_1)

Factory-shape PTs moved onto our F-16 SHs, plus new Taiwan / Greek versions. `sh make.sh OUTDIR` = make_pts.py
(template PT with our hardpoint layout + old names + loadout) -> ../perf/f16_perf.cjs (specs.txt) -> env_land_feel.

| PT | aircraft | SH | engine | loadout (hp4 / hp5 / hp6 / hp7, hp3 F350 tank) |
|---|---|---|---|---|
| F16G | F-16A Netz Blk 10 | f16g.SH (Israeli camo on F16_36) | F100-PW-200 | Mk-84 / Mk-84 / Python 3 / Python 3 |
| F31E | F-16D Barak II Blk 40 (Brakeet) | f16bk.SH (Israeli camo on spine F16D_11) | F110-GE-100 | GBU-24 / GBU-12 / AIM-9L / Python 4 |
| F16U | F-16I Sufa Blk 52 | f16is.SH | F100-PW-229 | GBU-31 / GBU-12 / Python 4 / AIM-120C |
| F31F | F-16C Blk 52+ | f16cc.SH | F100-PW-229 | GBU-31 / GBU-12 x2 / AIM-120C / AIM-120C |
| F16CC | F-16V Blk 70 ROCAF | f16cc.SH | F110-GE-129 | Harpoon / AGM-65G / AIM-9X / AIM-120D |
| F16DG | F-16D Blk 50 Hellenic AF | f16dg.SH (= spine F16D_11) | F110-GE-129 | GBU-31 / HARM / AIM-9X / AIM-120D |
| F16DPL | F-16D Blk 52+ Polish AF (Jastrząb) | f16i.SH (grey spine + CFT) | F100-PW-229 | GBU-31 / AGM-65G / AIM-9X / AIM-120D |
| F16B | F-16B Blk 20 ROCAF | f16d.SH (plain two-seat) | F100-PW-220 | Harpoon / AGM-65G / AIM-9L / AIM-120C |

Liveries: `IS_TEX=_f16g.PIC python3 ../../f16is.py F16_36.SH _F16.PIC ../../src/is_tex/F16IS_ref.png F16G.SH _F16G.PIC`
(F16BK the same on the spine F16D with `IS_TEX=_f16bk.PIC`). f16cc / f16dg / f16d use the shared sc8 _F16.PIC
(fc2e860f, renders of F16/F16D/F16XL 0 px different from 1c2dfd23). Taiwan / Greek = standard grey, no unit markings yet.
All PTs use the F-16 cockpit f16c.HUD.
