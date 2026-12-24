# A-4 Skyhawk (A4.SH) point fit to the A-4M line drawing

`sh build.sh OUT.SH` -> A4_1.SH (md5 ccbd722f). Only vertex positions of the stock SH change (Kuoyi rule: modify the
existing SH, no rebuild; factory shadow a4_s / wrecks and _a4.PIC kept; A4E.PT and A4M.PT both use a4.SH).

Overlay check: run `ovl.py new_faces.json out.png [old_faces.json]` in a folder holding the line drawing as `ref.png`
and its plan view cropped (150,560,1250,1450) and rotated 37.45 deg as `plan_r.png` (side 9.4 px/unit, plan 9.475).
