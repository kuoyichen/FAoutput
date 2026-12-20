#!/bin/bash
# Nimitz overhaul, full build: bash nimz_make.sh <N>  -> /mnt/project-files/nimitz/v<N>/
# NIMZ.SH (hull/deck + wake) + _NIMZ.PIC + _NIMZH.PIC (hangar), NIMZT.SH (island, rotating SPS-48/49) + _NIMZT.PIC, NIMZ.NT, _WAKE.PIC,
# _N copies + official names, previews + overlay, zip.
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
N=$1; T=/tmp/nimz_make; rm -rf $T; mkdir -p $T/out
python3 $H/nimz_pic.py $R/PIC/_TICON.PIC $T/_NIMZ.PIC $T/pic.png
python3 $H/nimz_hangar_pic.py $R/PIC/_TICON.PIC $T/_NIMZH.PIC $T/hpic.png
python3 $H/nimz_build.py $R/SH/WASP.SH $T/NIMZ.SH | tail -3
python3 $H/nimzt_build.py $R/SH/WASP.SH $R/PIC/_TICON.PIC $T/NIMZT.SH $T/_NIMZT.PIC $T/nimzt_pic.png
python3 $H/../ship_wake/wake_curve.py $T/NIMZ.SH $T/out $N > $T/wake.log 2>&1 || { tail $T/wake.log; exit 1; }
python3 $H/nimz_nt.py $R/NT/NIMZ.NT $T/out/NIMZ.NT
python3 $R/tools/nt_check.py $T/out/NIMZ.NT | tail -1
python3 $R/tools/sh_empty82_check.py $T/out/NIMZ.SH $T/NIMZT.SH | tail -1
python3 $H/../ship_wake/trail_test.py $T/out/NIMZ.SH $T/out/_WAKE.PIC $T/trail.png $T/NIMZ.SH 2>&1 | grep -E "^OK|FAIL|error" || true
(cd $R && node tools/test_sh_flow.cjs $T/out/NIMZ.SH 2>&1 | tail -1; node tools/test_sh_flow.cjs $T/NIMZT.SH 2>&1 | tail -1)
python3 $H/nimz_overlay.py $T/NIMZ.SH $T/NIMZT.SH $T/ov.png
python3 $H/nimz_full_preview.py $T/out/NIMZ.SH $T/_NIMZ.PIC $T/NIMZT.SH $T/_NIMZT.PIC $T/prev.png
python3 $H/nimzt_preview.py $T/NIMZT.SH $T/_NIMZT.PIC $T/isl.png
D=/mnt/project-files/nimitz/v$N; rm -rf $D; mkdir -p $D
cp $T/out/NIMZ.SH $D/NIMZ.SH; cp $T/out/NIMZ.SH $D/NIMZ_$N.SH; cp $T/out/_WAKE.PIC $D/
cp $T/NIMZT.SH $D/NIMZT.SH; cp $T/NIMZT.SH $D/NIMZT_$N.SH
cp $T/_NIMZ.PIC $D/_NIMZ.PIC; cp $T/_NIMZ.PIC $D/_NIMZ_$N.PIC
cp $T/_NIMZH.PIC $D/_NIMZH.PIC; cp $T/_NIMZT.PIC $D/_NIMZT.PIC; cp $T/_NIMZT.PIC $D/_NIMZT_$N.PIC
cp $T/out/NIMZ.NT $D/NIMZ.NT; cp $T/out/NIMZ.NT $D/NIMZ_$N.NT
cp $T/prev.png $D/NIMZ_${N}_preview.png; cp $T/isl.png $D/NIMZ_${N}_island.png; cp $T/ov.png $D/NIMZ_${N}_overlay.png
(cd $D && zip -q NIMZ_$N.zip *.SH *.PIC *.NT)
md5sum $D/NIMZ.SH $D/NIMZT.SH $D/_NIMZ.PIC $D/_NIMZT.PIC $D/NIMZ.NT
