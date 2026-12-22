#!/bin/bash
# make.sh NAME N [BASEPT]: full ww2auto build of NAME_N into /mnt/project-files/ww2auto/NAME/vN
#  SH (generator + static-at-rest post-process), _NAME.PIC, NAME_N.PT, preview + overlay PNGs, ww2_check report,
#  plus official-name copies (NAME.SH, _NAME.PIC, NAME.PT) in the same folder (Kuoyi delivery rule 2026-12-02).
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
NAME=$1; N=$2; BASEPT=${3:-$R/PT/BF109F4.PT}
O=${OUT:-/mnt/project-files/ww2auto}/$NAME/v$N; T=/tmp/ww2auto/$NAME; mkdir -p $O $T
python3 $H/ww2auto.py $H/specs/$NAME.py $T ${NAME}_$N > $T/build.log 2>&1 || { tail -20 $T/build.log; exit 1; }
node $H/../stable_part/survey_json.cjs $T/${NAME}_$N.SH $T/T.json > $T/static.log 2>&1
python3 $H/../stable_part/stable_part.py $T/${NAME}_$N.SH $O/${NAME}_$N.SH $T/T.json >> $T/static.log 2>&1
VERIFY_TOL=${VERIFY_TOL:-1.3} node $H/../stable_part/verify.cjs $T/${NAME}_$N.SH $O/${NAME}_$N.SH >> $T/static.log 2>&1
cp $T/_$NAME.PIC $O/_${NAME}_$N.PIC
# Kuoyi 2026-12-17 (F9F): FOLD spec = outer wings fold up when parked -> static spread AND folded poses (fold_static)
if grep -q "^FOLD *= *dict" $H/specs/$NAME.py; then
  FR=$(python3 -c "import re;t=open('$H/specs/$NAME.py').read();print(round(float(re.search(r'^FOLD *= *dict\(.*roll=(-?[0-9.]+)',t,re.M).group(1))*65536/360))")
  node $H/../stable_part/survey_json.cjs $O/${NAME}_$N.SH $T/F.json > /dev/null
  W=$(python3 -c "import json;print(','.join('%x'%t['c4'] for t in json.load(open('$T/F.json'))['targets'] if t['fold']))")
  cp $O/${NAME}_$N.SH $T/prefold.SH; FOLDCHK="--fold-orig $T/prefold.SH"
  python3 $H/../stable_part/fold_static.py $O/${NAME}_$N.SH $T/fold.SH $W 0 0 $FR > $T/fold.log 2>&1 || { tail -3 $T/fold.log; exit 1; }
  node $H/../stable_part/verify_fold.cjs $O/${NAME}_$N.SH $T/fold.SH | grep "faces compared"; cp $T/fold.SH $O/${NAME}_$N.SH
fi
# Kuoyi 2026-12-14: carrier hook = ONE red line like F14.SH (degenerate triangle; FA drew the plate / solid versions badly)
grep -q "^HOOK *= *dict" $H/specs/$NAME.py && python3 $H/editcheck/wheel_hook_fix.py $O/${NAME}_$N.SH $O/${NAME}_$N.SH --hook-only | tail -1
node $H/ww2_pt.cjs $H/pt/$NAME.json $BASEPT $O/${NAME}_$N.PT > $T/pt.log
# Kuoyi 2026-12-22 (YF-23): pt/NAME_env.cjs = the aircraft's own flight envelope over the kept base flight model
if [ -f $H/pt/${NAME}_env.cjs ]; then node $H/pt/${NAME}_env.cjs $O/${NAME}_$N.PT $O/${NAME}_$N.PT > $T/env.log && python3 $R/tools/pt_envfix.py fix --inplace $O/${NAME}_$N.PT | tail -1; fi
# Kuoyi 2026-12-12: parked pitch from the built wheels (main + tail / nose wheel both on the ground)
python3 $H/ground_pitch.py $H/specs/$NAME.py $O/${NAME}_$N.SH $O/${NAME}_$N.PT $O/${NAME}_$N.PT | tail -1
# Kuoyi 2026-12-14 (HO229 crashed in external view): CRASHFIX=1 -> emulator twisted-face fix (5-15 min)
if [ -n "$CRASHFIX" ]; then python3 $H/../sh_crashfix_emu.py $O/${NAME}_$N.SH $T/cf.SH --e2 > $T/crashfix.log 2>&1 && cp $T/cf.SH $O/${NAME}_$N.SH; tail -1 $T/crashfix.log; fi
# Kuoyi 2026-12-16: wingtip vapour lines: CE points on the real wing tips + D0 ops in the stream (u2_core emits none)
python3 $H/editcheck/ce_tips.py $O/${NAME}_$N.SH $O/${NAME}_$N.SH | tr '\n' ' '; python3 $H/editcheck/vapor_ops.py $O/${NAME}_$N.SH $O/${NAME}_$N.SH
# Kuoyi 2026-12-17 (F86F flaps bent / cracked the wing): the model at rest must equal the build without the flaps
if grep -q "^FLAP *= *dict" $H/specs/$NAME.py; then
  WW2_NOFLAP=1 python3 $H/ww2auto.py $H/specs/$NAME.py $T/nf ${NAME}_nf > $T/nf.log 2>&1 && node $H/../stable_part/survey_json.cjs $T/nf/${NAME}_nf.SH $T/nf.json > /dev/null && \
  python3 $H/../stable_part/stable_part.py $T/nf/${NAME}_nf.SH $T/nf/nf_sp.SH $T/nf.json > /dev/null && \
  python3 $H/editcheck/rest_same.py $T/nf/nf_sp.SH $O/${NAME}_$N.SH | tee $O/${NAME}_${N}_rest_same.txt | tail -1
fi
cp $O/${NAME}_$N.SH $O/$NAME.SH; cp $O/_${NAME}_$N.PIC $O/_$NAME.PIC; cp $O/${NAME}_$N.PT $O/$NAME.PT
python3 $H/preview.py $O/$NAME.SH $O/_$NAME.PIC $O/${NAME}_${N}_preview.png parked
python3 $H/overlay.py $H/specs/$NAME.py $T/mesh.json $O/${NAME}_${N}_overlay.png ${OLD_MESH:-} || echo "no overlay (spec has no OVL)"
cp $T/mesh.json $O/mesh.json
(cd $R && python3 tools/shgen/ww2/ww2_check.py $O/$NAME.SH $O/_$NAME.PIC $O/$NAME.PT --orig $T/${NAME}_$N.SH ${FOLDCHK:-}) > $O/${NAME}_${N}_check.txt 2>&1 || true
# Kuoyi 2026-12-12: every WWII plane gets its own shadow (NAME_S.SH, the PT already names it) and real wrecks
# (NAME_A..D.SH + _NAMEW.PIC, wreck.py + emulator crash fix) in the same folder. NOWRECK=1 skips (quick tests).
if [ -z "$NOWRECK" ]; then
  python3 $H/shadow_sh.py $O/$NAME.SH $O/${NAME}_S.SH --png $O/${NAME}_${N}_shadow.png > $T/shadow.log 2>&1 || echo "SHADOW FAIL: $(tail -1 $T/shadow.log)"
  rm -rf /tmp/ww2wreck/$NAME; WOUT=/tmp/ww2wreck bash $H/wreck_all.sh $NAME | tail -1
  cp /tmp/ww2wreck/$NAME/${NAME}_[ABCD].SH /tmp/ww2wreck/$NAME/_${NAME}W.PIC $O/ 2>/dev/null || echo "WRECK FAIL"
  for k in A B C D; do cp /tmp/ww2wreck/$NAME/p_$k.png $O/${NAME}_${N}_wreck_$k.png 2>/dev/null; done
fi
grep -E "static|faces compared|bad" $T/static.log | tail -3
tail -1 $T/pt.log
grep -E "FAIL|WARN|----" $O/${NAME}_${N}_check.txt | tail -6
ls -la $O | awk '{print $5, $9}' | tail -n +4
