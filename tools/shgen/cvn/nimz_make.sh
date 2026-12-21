#!/bin/bash
# Nimitz overhaul (ship CVN68 since NIMZ_36), full build: bash nimz_make.sh <N>  -> /mnt/project-files/nimitz/v<N>/
# NIMZ.SH (hull/deck + wake) + _NIMZ.PIC + _NIMZH.PIC (hangar), NIMZT.SH (island, rotating SPS-48/49) + _NIMZT.PIC, NIMZ.NT, _WAKE.PIC,
# _N copies + official names, previews + overlay, zip.
# CVN=65 bash nimz_make.sh <N> -> USS Enterprise CVN65.* in /mnt/project-files/cvn65/v<N>/ (2026-12-21)
set -e -o pipefail
export CVN=${CVN:-68}; C=CVN$CVN
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
N=$1; T=/tmp/nimz_make; rm -rf $T; mkdir -p $T/out
python3 $H/nimz_pic.py $R/PIC/_TICON.PIC $T/_NIMZ.PIC $T/pic.png
python3 $H/cvn68_pic_apply.py $T/_NIMZ.PIC   # Kuoyi's deck/hull touch-ups (same deck on every CVN)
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
if [ $CVN = 68 ]; then D=/mnt/project-files/nimitz/v$N; else D=/mnt/project-files/cvn$CVN/v$N; fi; rm -rf $D; mkdir -p $D
cp $T/out/NIMZ.SH $D/${C}.SH; cp $T/out/_WAKE.PIC $D/
cp $T/NIMZT.SH $D/${C}T.SH
cp $T/_NIMZ.PIC $D/_${C}.PIC; cp $T/_NIMZH.PIC $D/_${C}H.PIC; cp $T/_NIMZT.PIC $D/_${C}T.PIC
cp $T/out/NIMZ.NT $D/${C}.NT
# wreck (Kuoyi rule: every new ship gets its own wreck from the new ship): burnt deck PIC + textured ship without x86, sinking
python3 $H/cvn68_wreck_pic.py $T/_NIMZ.PIC $D/_${C}_A.PIC > /dev/null
NIMZ_WRECK=1 python3 $H/nimz_build.py $R/SH/WASP.SH $T/${C}W.SH | tail -1
python3 $H/../ship_sink/sink_build.py $T/${C}W.SH $T/sink 1 > /dev/null && cp $T/sink/${C}W.SH $D/${C}_A.SH
python3 $R/tools/sh_empty82_check.py $D/${C}_A.SH | tail -1
python3 $H/cvn68_ot.py "$D/~${C}T.OT" > /dev/null
cp $T/prev.png $D/${C}_${N}_preview.png; cp $T/isl.png $D/${C}_${N}_island.png; cp $T/ov.png $D/${C}_${N}_overlay.png
md5sum $D/${C}.SH $D/${C}_A.SH $D/_${C}_A.PIC $D/${C}T.SH $D/_${C}.PIC $D/_${C}H.PIC $D/_${C}T.PIC $D/${C}.NT "$D/~${C}T.OT"
