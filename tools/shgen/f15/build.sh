#!/bin/sh
# F15_1/F15_2: Kuoyi's hand-tuned F15.SH (repo SH/F15.SH) -> fixed copy
#   1. right intake-shoulder points 332/329/316 that the nose stretch missed: fwd 38 -> 47 (mirror of the left side) = the crack
#   2. LOD1/LOD2 get the same LOD0 edits (factory F15.SH -> Kuoyi's) by IDW of displacements; LOD1 nose gear +12
#   3. nose gear C4 (0x3ce6) fwd 53 -> 65 = wheel under the line drawing's nose wheel
#   4. FC normal + plane point recomputed for every main-buffer face whose stored plane no longer fits (stale after the stretch)
# F15_3: + animated afterburner flame (sh_ab_flame.py F15: 62 long, 3 frames in _F15.PIC, grows in 3 s)
#        + 3D gear with spinning wheels from the original gear textures (f15_gear.py)
# F15_4: + moving surfaces (f15_ctl.py); gear flat faces split into triangles
# F15_6: + pylons and stores (f15_stores.py, per Kuoyi's F15.PT)
# F15_5: + right wing-root slit closed (shoulder points 337/341/342 mirror the left side), right outer wing wedge closed (f15_rootfix.py)
# F15_13: + concave faces made convex (see the convex fix step)
# F15_16/17: CAMO=2 f15c_camo2.py (texel-only patches; F15_16 = F15C_BASE=151 F15C_CAMO=53, F15_17 = F15C_BASE=157 F15C_CAMO=159 F15C_BASE149=156 F15C_LINES=158)
# F15J_1: CAMO=J f15j_flame.py (F-15CJ flame livery, then build_f15j.sh)
# F15_12 (rejected by Kuoyi 2026-12-24: face-shaped patches look unnatural): two-tone grey camo f15c_camo.py, opt-in CAMO=1;
#   default = F15_11 (original paint)
# usage: sh build.sh OUT.SH [OUT.PIC]   (needs node, python3 + keystone-engine; factory SH unpacked from Lib_factory/FA_2.LIB)
#        without OUT.PIC only the F15_2 shape fix is built
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; OUT=$1; T=$(mktemp -d)
python3 $R/tools/falib.py unpack $R/Lib_factory/FA_2.LIB $T/lib >/dev/null 2>&1 || true
node $H/vexp.cjs $T/lib/F15.SH $T/vf.json
node $H/vexp.cjs $H/src/F15_kuoyi.SH $T/v.json
echo '{"332":[16,47,4],"329":[16,47,-2],"316":[16,47,-2]}' > $T/glove.json
python3 $H/lodxfer.py $T/vf.json $T/v.json $T/map.json $T/glove.json
node $H/apply.cjs $H/src/F15_kuoyi.SH $T/map.json $T/a.SH
python3 $H/c4fwd.py $T/a.SH 3ce6 65
# F15_2: main gear (strut C4 0x3dcd/0x3e1d, wheel C4 0x3d33/0x3d80) fwd +5 = wheel under the drawing's main wheel; LOD1 main gear +5
for o in 3d33 3d80; do python3 $H/c4fwd.py $T/a.SH $o 8; done
for o in 3dcd 3e1d; do python3 $H/c4fwd.py $T/a.SH $o 16; done
# F15_5 root fix: right fuselage-shoulder outer edge was 1 unit inboard of the left one (x 19 vs -20), so the right
#   wing-root edge floated above the slanted shelf face = sky slit seen from in front/above; mirror the left side
echo '{"337":[20,-4,5],"341":[20,27,5],"342":[19,47,4]}' > $T/root.json
node $H/apply.cjs $T/a.SH $T/root.json $T/a2.SH
#   + right outer wing: the extra point 377 stood 0.5 above the wing edge 381->378 = sky wedge along the trailing part
python3 $H/f15_rootfix.py $T/a2.SH $T/a.SH
# F15_13 convex fix (F-4E crash lesson: FA's flat filler 0x4c6ecc crashes on concave faces):
#   hole behind the canopy (Kuoyi 2026-12-24): right spine point 115 was stretched to fwd 50, left mirror 112 to 54 -> 54
#   2nd hole behind the canopy (Kuoyi 22:25): left point 103 had been moved to (-3,57,6), below the edge 112-119 it sits on
#   in the factory file -> faces 0x262b/0x2672 folded down; back on that edge at (-3,56,9)
#   canopy rail 114/117 up 1 (faces 0x2789/0x27c0 dented in); LOD2 spine 831/837/844 (source ids) had been pushed past their
#   neighbours by the LOD IDW (spike face 0x747f), 842 back to its stock up 8 (0x750a dent)
echo '{"103":[-3,56,9],"115":[3,54,9],"114":[-5,57,8],"117":[5,57,8],"831":[0,45,5],"837":[0,35,6],"844":[0,35,6],"842":[0,-9,8]}' > $T/cvx.json
node $H/apply.cjs $T/a.SH $T/cvx.json $T/a3.SH; mv $T/a3.SH $T/a.SH
# F15_13: holes at the intake/fuselage joints: 5 faces renorm_all does not reach kept factory planes (f15_holefix.py)
python3 $H/f15_holefix.py $T/a.SH $T/a3.SH; mv $T/a3.SH $T/a.SH
if [ -z "$2" ]; then node $H/renorm_all.cjs $T/a.SH $OUT | tail -1; md5sum $OUT; exit 0; fi
node $H/renorm_all.cjs $T/a.SH $T/s2.SH | tail -1
PIC=$H/src/_F15_base.PIC   # unpainted picture (repo PIC/_F15.PIC = the camo build output since F15_22)
if [ "$CAMO" = J ]; then   # F15J_3: Kuoyi moved 3 spine points forward (his F15J.SH 79be70f4; F15J_4: 177 -> (0,37,7), his b4213d7c; F15J_5: 150/333 up 1, his 96ccc45d) so the grey spine is shorter
  echo '{"151":[-7,27,6],"154":[7,27,6],"177":[0,37,7],"150":[-16,27,7],"333":[16,27,7]}' > $T/spine.json
  cp $T/s2.SH $T/s2o.SH; node $H/apply.cjs $T/s2.SH $T/spine.json $T/sp.SH >/dev/null; node $H/renorm_all.cjs $T/sp.SH $T/s2.SH | tail -1
  F15J_ORIG=$T/s2o.SH python3 $H/f15j_flame.py $T/s2.SH $PIC $T/s3.SH $T/c.PIC; mv $T/s3.SH $T/s2.SH; PIC=$T/c.PIC   # F-15CJ flame livery
elif [ "$CAMO" = 2 ]; then python3 $H/f15c_camo2.py $T/s2.SH $PIC $T/s3.SH $T/c.PIC; mv $T/s3.SH $T/s2.SH; PIC=$T/c.PIC
elif [ -n "$CAMO" ]; then python3 $H/f15c_camo.py $T/s2.SH $PIC $T/s3.SH $T/c.PIC; mv $T/s3.SH $T/s2.SH; PIC=$T/c.PIC; fi
# F15_6: pylons + stores from Kuoyi's F15.PT (f15_stores.py); must run first (rel16 range of the stock tree)
python3 $H/f15_stores.py $T/s2.SH $T/st.SH | tail -2
python3 $H/../sh_ab_flame.py F15 $T/st.SH $PIC $T/fl.SH $2 --grow 3000
python3 $H/f15_gear.py $T/fl.SH $T/g.SH
# F15_4: moving stabilators / ailerons / rudders (f15_ctl.py)
python3 $H/f15_ctl.py $T/g.SH $OUT
md5sum $OUT $2
