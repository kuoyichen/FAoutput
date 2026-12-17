#!/bin/bash
# flap_port.sh NAME N BASE.SH MASTER.SH   (Kuoyi 2026-12-17: flaps on the Korean jets, keep his hand edits)
#  BASE   = this spec rebuilt WITHOUT the new feature (must be the SH his MASTER was edited from: same size)
#  MASTER = his current hand-edited SH (repo SH/NAME.SH)
#  builds NAME_N with the spec as it is now (e.g. FLAP added), ports his edits (port_edits incl. NEW-only buffers),
#  renormals, removes zero-area faces, then rest_same MASTER vs result (the model at rest must not change).
set -e
H=$(cd "$(dirname "$0")/.." && pwd); NAME=$1; N=$2; BASE=$3; MASTER=$4
OUT=${OUT:-/mnt/project-files/korea}; O=$OUT/$NAME/v$N
OUT=$OUT NOWRECK=1 VERIFY_TOL=${VERIFY_TOL:-1.5} bash $H/make.sh $NAME $N ${BASEPT:-$H/../../../PT/F86F.PT} | grep -E "TOTAL|FAIL|WARN" || true
T=/tmp/flap_port/$NAME; mkdir -p $T
python3 $H/editcheck/port_edits.py $BASE $MASTER $O/${NAME}_$N.SH $T/p.SH | tail -4
python3 $H/../sh_renormal.py $O/${NAME}_$N.SH $T/p.SH $T/r.SH | tail -1
python3 $H/editcheck/zero_area_fix.py $T/r.SH $T/z.SH | tail -1
cp $T/z.SH $O/${NAME}_$N.SH; cp $T/z.SH $O/$NAME.SH
python3 $H/editcheck/rest_same.py $MASTER $O/$NAME.SH > $O/${NAME}_${N}_rest_vs_master.txt; tail -1 $O/${NAME}_${N}_rest_vs_master.txt
