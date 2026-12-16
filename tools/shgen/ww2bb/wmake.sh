#!/bin/bash
# 一艘 wgeom 船全套：bash wmake.sh fletch OUTDIR [版本號]  → SH、PIC、NT、殘骸（下沉）、預覽、穿透檢查
set -e
cd "$(dirname "$0")"
S=$1; O=$2; V=${3:-1}
export BB_GEOM=wships.$S
N=$(python3 -c "import wships.$S as g; print(g.NAME, g.PICNAME, g.PICNAME_A, g.NT.get('ntname', g.NAME+'.NT'), g.REF_SIDE['img'] if hasattr(g,'REF_SIDE') else '')")
read NAME PIC PICA NTN REF <<< "$N"
mkdir -p $O/prev $O/w
python3 wpic.py $O/$PIC $O/prev/pic.png | tail -1
python3 bb_build.py ../../../SH/WASP.SH $O/$NAME.SH | tail -1
python3 wpic.py $O/$PICA --wreck | tail -1
python3 bb_build.py ../../../SH/WASP.SH $O/w/${NAME}_A.SH --wreck | tail -1
python3 ../ship_sink/sink_build.py $O/w/${NAME}_A.SH $O $V | cut -c1-60
python3 wnt.py $O/$NTN > $O/prev/nt.txt
python3 ../../nt_check.py $O/$NTN
python3 bb_test.py $O/$NAME.SH $O/$PIC $O/prev | grep -v 預覽
python3 wprev.py $O/$NAME.SH $O/$PIC $O/prev/p.png $REF
