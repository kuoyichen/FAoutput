#!/bin/bash
# one.sh NAME: rebuild NAME_2 (canopy rear fix) + twisted-face fix (Kuoyi asked 2026-12-11)
N=$1; H=/home/user/FAoutput/tools/shgen/ww2auto; R=$H/../../..
case $N in G4M1|LANCA|B25|B24) B=$R/PT/B17.PT;; ME262|ME163) B=$R/PT/F80.PT;; *) B=$R/PT/BF109F4.PT;; esac
O=/mnt/project-files/ww2auto/$N/v2
cd $H && VERIFY_TOL=1.8 ./make.sh $N 2 $B > /tmp/rb/$N.make.log 2>&1 || { echo "$N MAKE FAIL"; exit 1; }
cp $O/${N}_2.SH /tmp/rb/${N}_nofix.SH
python3 $H/../sh_crashfix_emu.py /tmp/rb/${N}_nofix.SH $O/${N}_2.SH --e2 --fast > /tmp/rb/$N.fix.log 2>&1 || { echo "$N FIX FAIL"; cp /tmp/rb/${N}_nofix.SH $O/${N}_2.SH; }
cp $O/${N}_2.SH $O/$N.SH
(cd $R && python3 tools/shgen/ww2/ww2_check.py $O/$N.SH $O/_$N.PIC $O/$N.PT --orig /tmp/ww2auto/$N/${N}_2.SH) > $O/${N}_2_check.txt 2>&1
echo "$N $(tail -1 /tmp/rb/$N.fix.log | cut -c1-150) | $(tail -1 $O/${N}_2_check.txt)"
