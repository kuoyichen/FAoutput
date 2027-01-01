#!/bin/sh
# Final long-nose F-4 SHs (Kuoyi approved 2026-12-25, "F4long_13"): sh tools/shgen/f4e/long_nose.sh [OUTDIR]
# src/F4E_kuoyi.SH = build.sh output that Kuoyi edited by hand in the SH Editor (whole nose raised 1 unit: body ring 74,
# NOSE and GUN parts).  f4e_lod_nose.cjs raises the two low-detail noses to match; F4EG/ED/EB are the same bytes with the
# texture name changed (_f4g / _f4d / _f4b).  NOTE: build.sh alone does NOT reproduce his nose edit; if the F-4E is rebuilt
# from build.sh, put his nose geometry (read it back from src/F4E_kuoyi.SH) into f4e_base.cjs / f4e_stores.py first.
set -e
D=$(cd "$(dirname "$0")" && pwd); OUT=${1:-/tmp/f4long}; mkdir -p "$OUT"
node "$D/f4e_lod_nose.cjs" "$D/src/F4E_kuoyi.SH" "$OUT/F4E.SH"
for v in g:F4EG d:F4ED b:F4EB; do
  python3 -c "import sys;b=open(sys.argv[1],'rb').read();n=b.count(b'_f4e.PIC');assert n==4,n;open(sys.argv[2],'wb').write(b.replace(b'_f4e.PIC',b'_f4${v%%:*}.PIC'))" "$OUT/F4E.SH" "$OUT/${v#*:}.SH"
done
python3 "$D/../../sh_empty82_check.py" "$OUT"/F4E*.SH | tail -1
