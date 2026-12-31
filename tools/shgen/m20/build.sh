#!/bin/sh
# M20_1: stock M20.SH nose + 3 rings for hand tuning, then twisted/thin face fix.  usage: sh build.sh OUT.SH
set -e; H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
python3 $H/nose_m20.py $H/../../../SH/M20.SH $T/n.SH | grep nose:
python3 $H/../sh_crashfix.py $T/n.SH $1 | tail -1
md5sum $1
