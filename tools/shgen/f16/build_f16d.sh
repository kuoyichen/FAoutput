#!/bin/sh
# F-16D two-seater (Kuoyi 2026-12-29): F16_29 SH + F16_30 PIC (build30.sh) + f16d_moves.py + the F/A-18 two-seat cockpit of SH/F18.SH
# copied in by f16d_cockpit.py.  Output PIC = _F16.PIC with the F18 cockpit pictures in new top rows (old v unchanged:
# still right for F16.SH).   usage: sh build_f16d.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; T=$(mktemp -d)
sh $H/build30.sh $T/f29.SH $T/f29.PIC >/dev/null
node $F15/vexp.cjs $T/f29.SH $T/v.json
python3 $H/f16d_moves.py $T/v.json $T/m.json
node $F15/apply.cjs $T/f29.SH $T/m.json $T/a.SH >/dev/null
node $F15/renorm_all.cjs $T/a.SH $T/b.SH >/dev/null
python3 $H/f16d_cockpit.py $T/b.SH $T/f29.PIC $1 $2
rm -rf $T
md5sum $1 $2; ls -l $1
