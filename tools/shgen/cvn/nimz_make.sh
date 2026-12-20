#!/bin/bash
# Nimitz overhaul (ship CVN68 since NIMZ_36), full build: bash nimz_make.sh <N>  -> /mnt/project-files/nimitz/v<N>/
# NIMZ.SH (hull/deck + wake) + _NIMZ.PIC + _NIMZH.PIC (hangar), NIMZT.SH (island, rotating SPS-48/49) + _NIMZT.PIC, NIMZ.NT, _WAKE.PIC,
# _N copies + official names, previews + overlay, zip.
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
N=$1; T=/tmp/nimz_make; rm -rf $T; mkdir -p $T/out
python3 $H/nimz_pic.py $R/PIC/_TICON.PIC $T/_NIMZ.PIC $T/pic.png
python3 $H/cvn68_pic_apply.py $T/_NIMZ.PIC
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
# NIMZ_36: the ship is CVN68 now (Kuoyi keeps the stock NIMZ): official names only (8.3; the version is the folder)
D=/mnt/project-files/nimitz/v$N; rm -rf $D; mkdir -p $D
cp $T/out/NIMZ.SH $D/CVN68.SH; cp $T/out/_WAKE.PIC $D/
cp $T/NIMZT.SH $D/CVN68T.SH
cp $T/_NIMZ.PIC $D/_CVN68.PIC; cp $T/_NIMZH.PIC $D/_CVN68H.PIC; cp $T/_NIMZT.PIC $D/_CVN68T.PIC
cp $T/out/NIMZ.NT $D/CVN68.NT
# wreck (Kuoyi rule: every new ship gets its own wreck from the new ship): burnt deck PIC + textured ship without x86, sinking
python3 $H/cvn68_wreck_pic.py $T/_NIMZ.PIC $D/_CVN68_A.PIC > /dev/null
NIMZ_WRECK=1 python3 $H/nimz_build.py $R/SH/WASP.SH $T/CVN68W.SH | tail -1
python3 $H/../ship_sink/sink_build.py $T/CVN68W.SH $T/sink 1 > /dev/null && cp $T/sink/CVN68W.SH $D/CVN68_A.SH
python3 $R/tools/sh_empty82_check.py $D/CVN68_A.SH | tail -1
python3 $H/cvn68_ot.py "$D/~CVN68T.OT" > /dev/null
cp $T/prev.png $D/CVN68_${N}_preview.png; cp $T/isl.png $D/CVN68_${N}_island.png; cp $T/ov.png $D/CVN68_${N}_overlay.png
md5sum $D/CVN68.SH $D/CVN68_A.SH $D/_CVN68_A.PIC $D/CVN68T.SH $D/_CVN68.PIC $D/_CVN68H.PIC $D/_CVN68T.PIC $D/CVN68.NT "$D/~CVN68T.OT"
