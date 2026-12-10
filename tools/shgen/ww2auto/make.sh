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
node $H/ww2_pt.cjs $H/pt/$NAME.json $BASEPT $O/${NAME}_$N.PT > $T/pt.log
cp $O/${NAME}_$N.SH $O/$NAME.SH; cp $O/_${NAME}_$N.PIC $O/_$NAME.PIC; cp $O/${NAME}_$N.PT $O/$NAME.PT
python3 $H/preview.py $O/$NAME.SH $O/_$NAME.PIC $O/${NAME}_${N}_preview.png parked
python3 $H/overlay.py $H/specs/$NAME.py $T/mesh.json $O/${NAME}_${N}_overlay.png ${OLD_MESH:-}
cp $T/mesh.json $O/mesh.json
(cd $R && python3 tools/shgen/ww2/ww2_check.py $O/$NAME.SH $O/_$NAME.PIC $O/$NAME.PT --orig $T/${NAME}_$N.SH) > $O/${NAME}_${N}_check.txt 2>&1 || true
grep -E "static|faces compared|bad" $T/static.log | tail -3
tail -1 $T/pt.log
grep -E "FAIL|WARN|----" $O/${NAME}_${N}_check.txt | tail -6
ls -la $O | awk '{print $5, $9}' | tail -n +4
