#!/bin/sh
# F100C_7 = Kuoyi's edit2 (cockpit area moved aft 2, made from F100C_5 = already has flame + F2-safe hook) + bigger flame
# + zero-area faces removed (4 cockpit-rear faces collapsed by the edit).  usage: sh build7.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${W:-/tmp/f100/w7}; mkdir -p $W
python3 $H/flame_size.py $H/F100C_kuoyi_edit2.SH $W/a.SH 5 -5 6
python3 $H/../editcheck/zero_area_fix.py $W/a.SH $1 | tail -1
