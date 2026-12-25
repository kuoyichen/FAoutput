#!/bin/sh
# F-15EX Eagle II (Kuoyi 2026-12-25): the F-15E shape (build.sh pipeline) with the F-15C's simple top camouflage
# (texture _f15x.PIC: the E2 name has 9 bytes; f15c_camo2.py patches: 2 wings, 2 stabilators, outer fin sides) in the EX colours of his photo: grey 157 body
# (= F-15E grey) with steel-blue 143 patches (lit, the closest FA gets to the photo) and a blue nose cone 141; newest US weapons, no tanks (f15ex_pt.py).
# usage: sh build_f15ex.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; F=$H/../f15; T=$(mktemp -d)
sh $F/build.sh $T/s2.SH >/dev/null
F15C_CAMO=${F15EX_CAMO:-143} F15C_CAMO_FIN=${F15EX_CAMO:-143} F15C_NOSE=${F15EX_NOSE:-141} \
  python3 $F/f15c_camo2.py $T/s2.SH $R/tools/shgen/f15/src/_F15_base.PIC $T/k.SH $T/k.PIC | tail -1
F15E_BODY=${F15EX_BODY:-146} python3 $H/f15e_look.py $T/k.SH $T/k.PIC $T/a.SH $T/a.PIC
python3 $H/../sh_hdr_shrink.py $T/a.SH $T/b.SH
python3 $H/f15e_stores.py $T/b.SH $T/st.SH | tail -1
python3 $H/../sh_ab_flame.py F15 $T/st.SH $T/a.PIC $T/fl.SH $2 --grow 3000 | tail -1
python3 $F/f15_gear.py $T/fl.SH $T/g.SH | tail -1
python3 $F/f15_ctl.py $T/g.SH $T/c0.SH | tail -1
python3 $H/f15e_hand14.py $T/c0.SH $T/c.SH | tail -1
python3 -c "import sys; d=open(sys.argv[1],'rb').read(); n=d.count(b'_f15.PIC\0'); assert n==3,n; open(sys.argv[2],'wb').write(d.replace(b'_f15.PIC\0',b'_f15x.PIC'))" $T/c.SH $1
python3 $H/f15ex_pt.py $R/PT/F15E.PT $3 >/dev/null
md5sum $1 $2 $3
