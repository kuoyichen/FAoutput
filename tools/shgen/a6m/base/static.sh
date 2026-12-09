#!/bin/bash
# ZERO21: Kuoyi's static-at-rest rule (fa-static-at-rest-rule): elevators via stable_part.py, wing tips spread AND
# folded via fold_static.py (roll 16384 = 90 deg, right +). Usage: bash static.sh IN.SH OUT.SH
set -e
SP=/home/user/FAoutput/tools/shgen/stable_part; T=/tmp/_z21_T.json
node $SP/survey_json.cjs "$1" $T
python3 $SP/stable_part.py "$1" /tmp/_z21_s.SH $T
W=$(python3 -c "import json;print(','.join('%x'%t['c4'] for t in sorted(json.load(open('$T'))['targets'], key=lambda t: t['c4']) if t['fold']))")
python3 $SP/fold_static.py /tmp/_z21_s.SH "$2" $W 0 0 16384
node $SP/verify.cjs "$1" /tmp/_z21_s.SH x $(python3 -c "import json;print(','.join('%x'%t['c4'] for t in json.load(open('$T'))['targets'] if t['ctl']))") | head -1
node $SP/verify_fold.cjs /tmp/_z21_s.SH "$2" | grep "faces compared"
