# A-4 Skyhawk (A4.SH) point fit to the A-4M line drawing

`sh build.sh OUT.SH` -> A4_1.SH (md5 ccbd722f). Only vertex positions of the stock SH change (Kuoyi rule: modify the
existing SH, no rebuild; factory shadow a4_s / wrecks and _a4.PIC kept; A4E.PT and A4M.PT both use a4.SH).

Overlay check: run `ovl.py new_faces.json out.png [old_faces.json]` in a folder holding the line drawing as `ref.png`
and its plan view cropped (150,560,1250,1450) and rotated 37.45 deg as `plan_r.png` (side 9.4 px/unit, plan 9.475).

## A4_11 (2026-12-26): gear + moving surfaces + stores
Build: `python3 a4_gear.py A4_1.SH g.SH && python3 a4_stores.py g.SH s.SH && python3 a4_ctl.py s.SH OUT.SH`;
PIC: `python3 a4_pic.py PIC/_A4.PIC OUT.PIC` (nose wheel cleaned + rocket-pod front tubes, A4_13); PTs: `node a4_pts.cjs` (park 3 deg) + env_land_feel + `a4_pt_hards.py`.

## A4_17 / A4E_4 (2026-12-26, Kuoyi "滿意 A4 結案") = repo SH/A4.SH, SH/A4E.SH
Stores: X fins (fins only, 45 deg), short pylons clear of flaps/ailerons, rocket pod flat front with tube picture
(`a4_pic.py` lau()), wing bombs 14 / Mavericks 9 / pods 7 units forward of the PT stations (`FWD_KIND_SHIFT`).
A4E.SH = A4.SH + Kuoyi's flat-spine edit (his byte diff vs A4_13, all below 0xb864: re-apply it after any rebuild)
+ texture names `_a4e.PIC`; _A4E.PIC = copy of _A4.PIC; PT/A4E.PT -> a4e.SH. PTs: `a4_pt_hards.py` (wing hp fwd 3 / 1).
