#!/bin/sh
# A7_3 (2026-12-26): A7_2 (Kuoyi's edit + moved parts) -> crash line fix -> 3D gear -> stores (his PT) -> wing fold
# (+ static poses) -> stabs / ailerons -> parked LOD selector.   usage: sh build3.sh A7_2.SH OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$H/..; T=$(mktemp -d)
python3 $H/a7_linefix.py $1 $T/a.SH
python3 $H/a7_gear.py $T/a.SH $T/g.SH
python3 $H/a7_stores.py $T/g.SH $T/s.SH | grep -E 'wrote|dropped' | sort | uniq -c
python3 $H/a7_fold.py $T/s.SH $T/f.SH | tee $T/fold.txt | tail -1
C4=$(sed -n 's/.*panel C4s R 0x\([0-9a-f]*\) L 0x\([0-9a-f]*\),.*/\1,\2/p' $T/fold.txt)
ROLL=$(sed -n 's/.*roll \([0-9]*\)$/\1/p' $T/fold.txt)
python3 $S/stable_part/fold_static.py $T/f.SH $T/fs.SH $C4 0 0 $ROLL | tail -1
python3 $H/a7_ctl.py $T/fs.SH $T/c.SH | tail -1
python3 $H/a7_lodsel.py $T/c.SH $2 | tail -1
md5sum $2; ls -l $2
