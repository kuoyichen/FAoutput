#!/bin/sh
# F-16 spine / CFT variants with real new geometry (Kuoyi 2026-12-29): F16D = two-seat + dorsal spine (Brakeet / D+),
# F16CC = one-seat + CFTs (Greece / Poland / UAE), F16I = two-seat + spine + CFTs (Sufa, Block 52+/60/70 two-seat).
# Bases: build35.sh (F16_35 one-seat, F16D_6 two-seat, shared _F16.PIC), then f16_spine_cft_lod1.py (LOD 1 hint),
# f16_spine_cft.py (new points / faces, hidden old faces skipped, draw order) and remove_dead shcompact (+ verify).
# usage: sh build_spine_cft.sh OUTDIR      -> OUTDIR/F16D.SH F16CC.SH F16I.SH _F16.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; RD=$H/../../../remove_dead/tools; T=$(mktemp -d); O=$1
mkdir -p $O
if [ -n "$BASE35" ]; then cp $BASE35/F16.SH $T/c.SH; cp $BASE35/F16D.SH $T/d.SH; cp $BASE35/_F16.PIC $O/_F16.PIC; else sh $H/build35.sh $T/c.SH $T/d.SH $O/_F16.PIC >/dev/null; fi
one() {   # base flags out
  node $F15/vexp.cjs $1 $T/v.json
  python3 $H/f16_spine_cft_lod1.py $T/v.json $T/m.json $2 >/dev/null
  node $F15/apply.cjs $1 $T/m.json $T/a.SH >/dev/null
  node $F15/renorm_all.cjs $T/a.SH $T/b.SH >/dev/null
  python3 $H/f16_spine_cft.py $T/b.SH $T/n.SH $2 | grep -E "points"
  python3 $RD/shcompact.py $T/n.SH $3 | tail -1
  python3 $RD/verify.py $T/n.SH $3 | tail -1
}
one $T/d.SH S $O/F16D.SH
one $T/c.SH C $O/F16CC.SH
one $T/d.SH SC $O/F16I.SH
rm -rf $T
md5sum $O/*.SH $O/_F16.PIC; ls -l $O
