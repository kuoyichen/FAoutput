#!/bin/bash
# 一艘航艦全流程：bash cv_make.sh <ship> <版本N>  → /mnt/project-files/ww2cv/<NAME>/v<N>/（正式名 + _N 名 + 殘骸 + 尾跡貼圖 + 預覽/疊圖 + zip）
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..
s=$1; N=$2; NAME=$(echo $s | tr a-z A-Z)
T=/tmp/cv_$s; rm -rf $T; mkdir -p $T/out
python3 $H/cv_pic.py $s $R/PIC/_TICON.PIC $T/_$NAME.PIC $T/pic.png
python3 $H/cv_build.py $s $R/SH/WASP.SH $T/$NAME.SH | tail -4
python3 $H/../ship_wake/wake_curve.py $T/$NAME.SH $T/out $N > $T/wake.log 2>&1 || { tail $T/wake.log; exit 1; }
# 攔截索（照 CVN68 畫線，Kuoyi 2026-12-21）：位置 = F2 攔截框，寬 = 甲板上的 WIRE_SPAN
WX=$(cd $H && python3 -c "import importlib; S = importlib.import_module('ships.$s'); print(*S.WIRE_SPAN)")
cp $T/out/$NAME.SH $T/nowire.SH
python3 $H/../ship_wires/ship_wires.py $T/out/$NAME.SH $T/out/w.SH --x0 ${WX% *} --x1 ${WX#* } | tail -1
mv $T/out/w.SH $T/out/$NAME.SH; cp $T/out/$NAME.SH $T/out/${NAME}_$N.SH
python3 $H/cv_nt.py $s $R/NT/ESSE.NT $T/out/$NAME.NT > $T/nt.log
python3 $R/tools/nt_check.py $T/out/$NAME.NT | tail -1
python3 $R/tools/shgen/sh_crashfix.py $T/out/$NAME.SH | head -1
python3 $H/../ship_wake/trail_test.py $T/nowire.SH $T/out/_WAKE.PIC $T/trail.png $T/$NAME.SH 2>&1 | grep -E "^OK|FAIL|error" || true
(cd $R && node tools/test_sh_flow.cjs $T/out/$NAME.SH 2>&1 | tail -1)
python3 $H/cv_overlay.py $s $T/$NAME.SH $T/ov.png
python3 $H/cv_preview.py $T/out/$NAME.SH $T/_$NAME.PIC $T/prev.png
D=/mnt/project-files/ww2cv/$NAME/v$N; rm -rf $D; mkdir -p $D
cp $T/out/$NAME.SH $T/out/${NAME}_$N.SH $T/out/_WAKE.PIC $D/
cp $T/_$NAME.PIC $D/_$NAME.PIC; cp $T/_$NAME.PIC $D/_${NAME}_$N.PIC
cp $T/out/$NAME.NT $D/$NAME.NT; cp $T/out/$NAME.NT $D/${NAME}_$N.NT
# 殘骸（比照 WASP_A：同船形 + 燒焦甲板，Kuoyi 2026-12-15）
CV_WRECK=1 python3 $H/cv_pic.py $s $R/PIC/_TICON.PIC $D/_${NAME}_A.PIC
CV_WRECK=1 python3 $H/cv_build.py $s $R/SH/WASP.SH $D/${NAME}_A.SH | grep -E "rel16" || true
cp $T/prev.png $D/${NAME}_${N}_preview.png; cp $T/ov.png $D/${NAME}_${N}_overlay.png
(cd $D && zip -q ${NAME}_$N.zip *.SH *.PIC *.NT)
md5sum $D/$NAME.SH $D/_$NAME.PIC $D/$NAME.NT
