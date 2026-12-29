# F-16 livery loadouts (Kuoyi 2026-12-29, livery3)

Kuoyi: Taiwan carries Harpoon + Maverick, the others free and varied, rocket pods on one or two, centreline tank on all,
Thunderbirds only wingtip missiles + gun. `livery_loadout.py` edits the livery2 PTs (z/ -> out/): hardpoint default store,
max weight (2 x store + 200, only raised) and maxWt (+ the raise); bomb-capable hp3/4/5 sit 3 units lower than drawn
(-17/-10/-10, release clearance rule).

| PT | inner hp4 | mid hp5 | outer hp6 | tip hp7 | centre hp3 | pod hp9 |
|---|---|---|---|---|---|---|
| F16T_3 ROCAF Apollo | AGM-84D Harpoon | AGM-65G Maverick | AIM-9X | AIM-120D (MK12) | F350 tank | EM Attack |
| F16N_3 Navy aggressor | LAU-61 Hydra | Mk-82 | AIM-9X | AIM-9X | F350 tank | EM Attack |
| F16IS_3 Sufa desert | Mk-84 | GBU-12 (PAVEWAY.JT) | AIM-9X | AIM-120D | F350 tank | EM Attack |
| F16TI_3 Tiger | LAU-10 Zuni | AGM-88C HARM | AIM-9X | AIM-120D | F350 tank | EM Attack |
| F16TB_4 Thunderbirds | - | - | - | AIM-120 | - | - |

All in repo SH/ PIC/ PT/ and LIB/JKP601.txt (next JKP build).

## F-2A (MTF2.SH / F31V.PT, Kuoyi 2026-12-29)
JKP's Japanese F-2 overwritten in place on the new F-16 shape (F16_36): `sh build_f2.sh MTF2.SH _MTF2.PIC F31V.PT`
(f16f2.py, refs ref/F2_3view.png + ref/F2_texture.png: blue digital sea camo, white radome, fin dragon "60th Anniversary").
PT = F16T layout: hp4 + hp5 AGM-84D Harpoon (4), hp6 AIM-9X, hp7 AIM-120D (MK12), hp3 F350 tank, maxWt 45,000.
