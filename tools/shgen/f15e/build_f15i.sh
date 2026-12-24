#!/bin/sh
# F-15I (Kuoyi 2026-12-24): the new F-15E shape (build.sh pipeline) with the IAF desert camouflage of his reference
# 4-view (ref/F15I_4view.png, f15i_look.py), texture _f15i.PIC, PT = stock F15I.PT with the F-15E station positions.
# usage: sh build_f15i.sh OUT.SH OUT.PIC OUT.PT
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; F=$H/../f15; T=$(mktemp -d)
sh $F/build.sh $T/s2.SH >/dev/null
python3 $H/f15e_look.py $T/s2.SH $R/tools/shgen/f15/src/_F15_base.PIC $T/e.SH $T/e.PIC
python3 $H/f15i_look.py $T/e.SH $T/e.PIC $T/a.SH $T/a.PIC
python3 $H/../sh_hdr_shrink.py $T/a.SH $T/b.SH
CFT_COL=151 python3 $H/f15e_stores.py $T/b.SH $T/st.SH | tail -1
python3 $H/../sh_ab_flame.py F15 $T/st.SH $T/a.PIC $T/fl.SH $2 --grow 3000 | tail -1
python3 $F/f15_gear.py $T/fl.SH $T/g.SH | tail -1
python3 $F/f15_ctl.py $T/g.SH $T/c.SH | tail -1
node $H/f15i_flatfix.cjs $T/c.SH $T/f0.SH | tail -1
node $H/f15i_greyside.cjs $T/f0.SH $H/src/_F15I_kuoyi.PIC $T/ff.SH | tail -1
python3 -c "import sys; d=open(sys.argv[1],'rb').read(); n=d.count(b'_f15.PIC\0'); assert n==3,n; open(sys.argv[2],'wb').write(d.replace(b'_f15.PIC\0',b'_f15i.PIC'))" $T/ff.SH $1
# Kuoyi hand-painted camo touch-ups (2026-12-25, 2 rounds; includes flame frames + his nose wheel): use his PIC as is
cp $H/src/_F15I_kuoyi.PIC $2
python3 $H/f15e_pt.py $R/PT/F15I.PT $3 >/dev/null
md5sum $1 $2 $3
