#!/bin/bash
# MQ-25A Stingray (Kuoyi 2026-12-27): ww2auto build of specs/MQ25.py (ROOT_FLOW root) + the KA-6D buddy refueling pod
# (buddy_pod.py --always, KC-130 hose logic, pod drawn in the SH, no .GAS) on the LEFT wing pylon.
#   bash build.sh N [OUTROOT]   -> OUTROOT/MQ25/vN (default /mnt/project-files/mq25): MQ25_N.SH/_MQ25_N.PIC/MQ25_N.PT
#   + official names, preview / overlay / check, own shadow MQ25_S.SH + wrecks MQ25_A..D.SH + _MQ25W.PIC.
# Right wing: fixed pylon + drop tank (ww2auto store slot, PT hp 4).  Pod fuel = PT hp 3 F350 (not drawn).
# Pod: x -30 (left), store top -5 (= pylon bottom, snug like the tank), centre fwd -9 (s 28.95 ft).
# Draw order (flow root): pod BEFORE the plane when eye x + 15 eye up > -105, i.e. above the plane through the pod top
# (x -30, up -5) and the right lower fuselage edge (x 15, up -8): seen from above the wing hides it, from the right
# the fuselage hides it; from below / the left it is drawn after the plane.
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$(dirname "$H"); R=$S/../..
N=$1; OUTR=${2:-/mnt/project-files/mq25}; O=$OUTR/MQ25/v$N
OUT=$OUTR bash $S/ww2auto/make.sh MQ25 $N $R/PT/KA6D.PT
# zero-area fix BEFORE the pod: the stowed hose / drogue faces are collapsed at rest and stretched by the x86
python3 $S/ww2auto/editcheck/zero_area_fix.py $O/MQ25_$N.SH $O/MQ25_$N.SH | tail -1
cp $O/MQ25_$N.SH /tmp/ww2auto/MQ25/nopod.SH   # pod-less input (buddy_pod_test.py)
python3 $S/buddy_pod.py $O/MQ25_$N.SH $O/MQ25_$N.SH --st 3 --at=-30,-5,-9 --always --split 1,15,-105 | tail -1
python3 $R/tools/sh_empty82_check.py $O/MQ25_$N.SH | tail -1
cp $O/MQ25_$N.SH $O/MQ25.SH
(cd $R && python3 tools/shgen/ww2/ww2_check.py $O/MQ25.SH $O/_MQ25.PIC $O/MQ25.PT) > $O/MQ25_${N}_check_pod.txt 2>&1 || true
grep -E "FAIL|WARN|----" $O/MQ25_${N}_check_pod.txt | tail -5
python3 $R/tools/pt_envfix.py check $O/MQ25.PT | tail -1
md5sum $O/MQ25_$N.SH; ls -l $O/MQ25_$N.SH
