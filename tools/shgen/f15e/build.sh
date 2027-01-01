#!/bin/sh
# F15E_1 (Kuoyi 2026-12-24): F-15E Strike Eagle from Kuoyi's F-15 (tools/shgen/f15 pipeline) instead of the stock F15E.SH
#   f15 shape fixes (build.sh without PIC = renorm stage) -> f15e_look.py (E paint 157 + black panel lines, two-seat cockpit)
#   -> sh_hdr_shrink (+1 KB) -> f15e_stores.py (CFTs, E stations / weapon shapes) -> AB flame -> 3D gear -> moving surfaces
#   -> texture name _f15e.PIC
# usage: sh build.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; F=$H/../f15; T=$(mktemp -d)
sh $F/build.sh $T/s2.SH >/dev/null
python3 $H/f15e_look.py $T/s2.SH $R/tools/shgen/f15/src/_F15_base.PIC $T/a.SH $T/a.PIC
python3 $H/../sh_hdr_shrink.py $T/a.SH $T/b.SH
python3 $H/f15e_stores.py $T/b.SH $T/st.SH | tail -1
python3 $H/../sh_ab_flame.py F15 $T/st.SH $T/a.PIC $T/fl.SH $2 --grow 3000 | tail -1
python3 $F/f15_gear.py $T/fl.SH $T/g.SH | tail -1
python3 $F/f15_ctl.py $T/g.SH $T/c.SH | tail -1
python3 -c "import sys; d=open(sys.argv[1],'rb').read(); n=d.count(b'_f15.PIC\0'); assert n==3,n; open(sys.argv[2],'wb').write(d.replace(b'_f15.PIC\0',b'_f15e.PIC'))" $T/c.SH $1
python3 $H/f15e_pt.py $R/PT/F15E2.PT $3 >/dev/null
md5sum $1 $2 $3
