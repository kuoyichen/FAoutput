#!/bin/bash
# (2026-12-15 minor fix 3 for b2) expects /tmp/mf3/NAME/orig.txt (path of the SH he edited) and /tmp/mf3/NAME/cf.SH = his SH after
# edit_check --fix, wheel_hook_fix and sh_crashfix_emu --e2; writes the next version folder with shadow, wrecks, check.
# post.sh NAME: new version from /tmp/mf3/NAME/cf.SH (Kuoyi minor fix 3 master)
n=$1; H=/home/user/FAoutput/tools/shgen/ww2auto; P=/mnt/project-files/ww2auto
V=$(dirname $(cat /tmp/mf3/$n/orig.txt)); N=$(( $(basename $V | tr -d v) + 1 )); O=$P/$n/v$N; mkdir -p $O; T=/tmp/mf3/$n
cp $T/cf.SH $O/${n}_$N.SH; cp $V/_$n.PIC $O/_${n}_$N.PIC
case $n in KI100|N1K) node $H/ww2_pt.cjs $H/pt/$n.json $(bash /tmp/b2tools/base.sh $n) $O/${n}_$N.PT > $T/pt.log && python3 $H/ground_pitch.py $H/specs/$n.py $O/${n}_$N.SH $O/${n}_$N.PT $O/${n}_$N.PT | tail -1;;
  *) cp $V/$n.PT $O/${n}_$N.PT;; esac
python3 /home/user/FAoutput/tools/pt_envfix.py fix --inplace $O/${n}_$N.PT > /dev/null
cp $O/${n}_$N.SH $O/$n.SH; cp $O/_${n}_$N.PIC $O/_$n.PIC; cp $O/${n}_$N.PT $O/$n.PT
cp /mnt/project-files/ww2auto/mf3b2/his/$n.SH $O/${n}_kuoyi_minorfix3.SH
python3 $H/shadow_sh.py $O/$n.SH $O/${n}_S.SH --png $O/${n}_${N}_shadow.png > $T/shadow.log 2>&1 || echo "SHADOW FAIL $n"
rm -rf $T/wr; mkdir -p $T/wr; cp $V/_${n}W.PIC $T/wr/ 2>/dev/null
python3 $H/wreck_spec.py $H/specs/$n.py $O/$n.SH $T/wr ABCD $O/_$n.PIC > $T/wreck.log 2>&1 || echo "WRECK FAIL $n $(tail -1 $T/wreck.log)"
for k in A B C D; do python3 $H/../sh_crashfix_emu.py $T/wr/${n}_$k.SH $O/${n}_$k.SH --e2 --fast > $T/wfix_$k.log 2>&1 || cp $T/wr/${n}_$k.SH $O/${n}_$k.SH; done
cp $T/wr/_${n}W.PIC $O/ 2>/dev/null || cp $V/_${n}W.PIC $O/
python3 $H/preview.py $O/$n.SH $O/_$n.PIC $O/${n}_${N}_preview.png parked > /dev/null 2>&1
(cd /home/user/FAoutput && python3 tools/shgen/ww2/ww2_check.py $O/$n.SH $O/_$n.PIC $O/$n.PT) > $O/${n}_${N}_check.txt 2>&1
echo "$n v$N $(grep -c "^FAIL" $O/${n}_${N}_check.txt) FAIL; $(ls $O | wc -l) files"
