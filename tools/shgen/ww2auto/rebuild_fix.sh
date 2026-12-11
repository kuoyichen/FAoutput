#!/bin/bash
# rebuild_fix.sh NAME: rebuild NAME_V (V env, default 3) with build-time crash-fix triangles (THIN_TRI) + the
# emulator crash fix for what is left (Kuoyi asked 2026-12-11).  If CODE does not fit, the fuselage gets 2 / 4 fewer
# ring points (WW2_KFUS).
N=$1; V=${V:-3}; H=/home/user/FAoutput/tools/shgen/ww2auto; R=$H/../../..
case $N in G4M1|LANCA|B25|B24|TBF|SBD) B=$R/PT/B17.PT;; ME262|ME163|HE162) B=$R/PT/F80.PT;; *) B=$R/PT/BF109F4.PT;; esac
O=/mnt/project-files/ww2auto/$N/v$V; L=/tmp/rb
ok=0
for d in 0 2 4 6 6:1.0 6:0.5 6:0; do
  t=${d#*:}; d=${d%%:*}; if [ "$t" != "$d" ]; then export WW2_THIN=$t; else unset WW2_THIN; fi
  if [ $d = 0 ]; then unset WW2_KFUS; else export WW2_KFUS=$d; fi
  cd $H && VERIFY_TOL=1.8 ./make.sh $N $V $B > $L/$N.make.log 2>&1 && ! grep -q "does not fit" $L/$N.make.log && { ok=1; break; }
done
[ $ok = 1 ] || { echo "$N MAKE FAIL"; exit 1; }
cp $O/${N}_$V.SH $L/${N}_nofix.SH
python3 $H/../sh_crashfix_emu.py $L/${N}_nofix.SH $O/${N}_$V.SH --e2 --fast > $L/$N.fix.log 2>&1 || { echo "$N FIX FAIL"; cp $L/${N}_nofix.SH $O/${N}_$V.SH; }
cp $O/${N}_$V.SH $O/$N.SH
python3 $H/preview.py $O/$N.SH $O/_$N.PIC $O/${N}_${V}_preview.png parked > /dev/null 2>&1
(cd $R && python3 tools/shgen/ww2/ww2_check.py $O/$N.SH $O/_$N.PIC $O/$N.PT --orig /tmp/ww2auto/$N/${N}_$V.SH) > $O/${N}_${V}_check.txt 2>&1
echo "$N KFUS-${WW2_KFUS:-0} THIN-${WW2_THIN:-2} $(tail -1 $L/$N.fix.log | cut -c1-150) | pre-fix $(grep -E '^----' $L/$N.make.log)"
