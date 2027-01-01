#!/bin/sh
# MR5_1: stock MR5.SH (Mirage 5) nose + 3 rings (fwd 90/82/75) for hand tuning (Kuoyi 2026-12-31 "原廠MR5機鼻加三環"),
# stock texture kept (UVs from the stock cone face of each sector, underlay colour copies like stock), then 扭面 fix.
# usage: sh build.sh OUT.SH
set -e; H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
NOSE_CFG=mr5 python3 $H/../m2k5/nose2.py $H/../../../SH/MR5.SH $T/n.SH > $T/n.log; grep nose: $T/n.log
python3 $H/../sh_crashfix.py $T/n.SH $1 > $T/c.log; tail -1 $T/c.log
md5sum $1
