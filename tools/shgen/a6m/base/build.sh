#!/bin/bash
# A6M2b Zero Model 21: KIN.SH -> A6M2B_N.SH/.PIC/.PT (thread "Build A6M2b Zero Model 21", 2026-12-06).
# Usage: bash build.sh NAME (e.g. A6M2B_1, ZERO21_1) ; F6F.PT = Kuoyi's F6F.PT (F6F_14 + his HUD) next to this script or $F6FPT
# Needs: ref.png (Kuoyi's A6M2b 3-view, 733x719) in /tmp/a6m for the overlay.
set -e
NAME=${1:-A6M2B_1}; R=/home/user/FAoutput; B=$R/tools/shgen/a6m/base; W=/tmp/a6m
mkdir -p $W/out; cp $B/*.py $B/*.cjs $W/; cp $R/tools/sh_editor_core.js $W/core.cjs; cp $R/tools/shgen/sh_subdivide.py $W/
cp $R/SH/KIN.SH $R/PIC/_KIN.PIC $W/
cd $W
python3 sh_scale2.py KIN.SH s1.SH 1.13                 # parts / headers x1.13 (vertices are set by the morph)
node vexp.cjs KIN.SH kin_m.json; node exp.cjs KIN.SH kinall.json >/dev/null
python3 morph_a6m.py kin_m.json map.json               # overlay-fitted outlines (10 units / m)
node apply.cjs s1.SH map.json m.SH
node fexp.cjs m.SH mf.json
python3 paint_a6m.py _KIN.PIC mf.json _A6M_w.PIC kinall.json patch.json    # silver, black cowl, prop blur, engine
python3 final_a6m.py m.SH f.SH patch.json              # normals, BSP planes, colours, rear seat removed, E2 name
node fexp.cjs f.SH ff.json
python3 hino.py f.SH ff.json _A6M_w.PIC f2.SH _A6M_2.PIC  # hinomaru on planar 3 texel/unit blocks
if [ "${NAME#ZERO21}" != "$NAME" ]; then
  # ZERO21 (2026-12-09): Kuoyi's A6M2B_2 edits (EDITS), new tailplane, crack fill, static-at-rest parts, ZERO21 names
  # ZERO21_2+: Z21_PAINT = whole-skin planar repaint (zero_paint.py) + rear deck + wing-root fill (needs VA 0x8000)
  P2=1; [ "$NAME" = "ZERO21_1" ] && P2=0
  if [ $P2 = 1 ]; then export Z21_PAINT=1 F6F_GROW=0x8000; fi
  [ "$NAME" = "ZERO21_2" ] && export Z21_SEAMS=0      # ZERO21_3+: panel seams on the skin
  case $NAME in ZERO21_2|ZERO21_3) export Z21_COMPACT=0;; esac   # 1043-row PIC: overflows FA's 1024-row table (gear-down crash); _5+ compact
  case $NAME in ZERO21_[1-5]) ;; *) export Z21_STORES=1 F6F_OSTW=20;; esac   # ZERO21_6+: bombs / tank at Kuoyi's ZERO21.PT hardpoints
  A6M_PIC=_ZERO21.PIC python3 $R/tools/shgen/a6m/a6m_build.py f2.SH _A6M_2.PIC out ${NAME}_0
  bash $B/static.sh out/${NAME}_0.SH out/$NAME.SH; rm out/${NAME}_0.SH; mv out/_${NAME}_0.PIC out/_$NAME.PIC
  if [ "$NAME" = "ZERO21_6" ]; then cp $B/ZERO21_6.PT out/$NAME.PT      # Kuoyi's own ZERO21.PT (2026-12-10: hardpoints for the stores)
  elif [ -n "$Z21_STORES" ]; then node $R/tools/shgen/a6m/zero21_fm.cjs $B/ZERO21.PT out/$NAME.PT   # ZERO21_7+: his 2nd PT + flight model
  else node $R/tools/shgen/a6m/a6m2b_pt.cjs ${F6FPT:-$B/F6F.PT} out/$NAME.PT ZERO21; fi
else
  python3 $R/tools/shgen/a6m/a6m_build.py f2.SH _A6M_2.PIC out $NAME
  node $R/tools/shgen/a6m/a6m2b_pt.cjs ${F6FPT:-$B/F6F.PT} out/$NAME.PT
fi
