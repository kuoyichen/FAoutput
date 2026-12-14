# WWII carriers (generic Essex/Shokaku pipeline)

Kuoyi 2026-12-14: more US and Japanese WWII carriers from the Essex (ESSEX.SH) and Shokaku (SHOK.SH) experience.
One engine for all ships, one spec file per ship in `ships/<name>.py` (measurements from Kuoyi's reference 3-views).

| file | what |
|---|---|
| cv_build.py | SH builder (WASP.SH container, 3 LODs + F2 table; from shok_build.py). Region must end < 32700 (rel16), hi LOD <= 900 verts |
| cv_pic.py | _NAME.PIC 256x256 (deck tiles, half-res marking tiles from `S.HALF`, hull tiles or dazzle side strips) |
| cv_nt.py | NAME.NT from ESSE.NT: shape/name, 15 hardpoints, exactly ONE primary $8 (rule 2026-12-09), eye |
| cv_overlay.py / cv_preview.py | red outline over the reference drawing / 6-view textured preview |

```
python3 cv_pic.py york ../../../PIC/_TICON.PIC _YORK.PIC pic.png
python3 cv_build.py york ../../../SH/WASP.SH YORK.SH
python3 ../ship_wake/wake_curve.py YORK.SH out 1          # curved wake (standing rule), ships _WAKE.PIC
python3 cv_nt.py york ../../../NT/ESSE.NT YORK.NT
python3 ../../nt_check.py YORK.NT
python3 ../ship_wake/trail_test.py out/YORK.SH out/_WAKE.PIC trail.png YORK.SH
python3 cv_overlay.py york YORK.SH overlay.png ; python3 cv_preview.py out/YORK.SH _YORK.PIC prev.png
```
NAME_A.SH (wreck) = copy of ESSE_A.SH. Repo SH/NAME.SH = wake version.

One command does everything (pic, build, wake, NT, all checks, overlay, preview, package to /mnt/project-files/ww2cv/NAME/vN):
`bash cv_make.sh <ship> <N>`. Reference drawings live in /mnt/project-files/ww2cv/ref/NAME.png.

Ships (all 1942-44, specs in ships/):
- US: YORK Yorktown CV-5, ENTE Enterprise CV-6 (Ms33 dazzle, SIDESTRIP), SARA Saratoga CV-3, RANG Ranger CV-4 (dazzle), INDE Independence CVL-22 (dazzle)
- IJN: SORY Soryu (v2 from the second drawing; v1 spec frozen as sory1.py for HIRY), HIRY Hiryu (port island), AKAG Akagi, RYUJ Ryujo, SHOH Shoho, TAIH Taiho, SHIN Shinano (green camo)

Spec tricks: `SIDESTRIP = True` projects the reference side views onto the hull (camo); `P.sampled()` traces deck marks
(numbers, circles, elevators, hinomaru) from the plan view by nearest-colour classes. Octagon funnels cost a lot of
rel16 space; square ones are cheap (Ranger went from 41 KB to 30 KB).

## Hi-res side camo (v2, 2026-12-15)
SIDESTRIP ships (ENTE, RANG, INDE, SHIN) use a tall PIC 256x768 (like stock _A10.PIC): rows 0..255 = normal tiles,
rows 256..767 = each side's 1024-px camo strip split into two 512-px halves (stbd cols 0..127, port 128..255),
hull faces split at fmid() and use u16 UVs (essex_build.UV16, set by set_ship). ~4x along the hull, ~2.7x vertical.
Spec can turn it off with STRIP_HI = False. sh_view now clips v to the PIC height.

## Wreck (_A) like WASP_A (2026-12-15, test on ENTE)
Stock WASP_A.SH = the same hull as WASP.SH with a burnt texture (_WASP_A.PIC 256x773, one large scorched deck zone).
`CV_WRECK=1 python3 cv_pic.py <ship> _TICON.PIC _<NAME>_A.PIC` and `CV_WRECK=1 python3 cv_build.py <ship> WASP.SH <NAME>_A.SH`:
same geometry (no wake), PIC +256 rows with two scorched deck span tiles placed in the two largest deck gaps
(burn_zones: clear of elevators, wires, marks), light soot blotches on hull/island tiles, texture name _<NAME>_A.PIC, u16 UVs.
