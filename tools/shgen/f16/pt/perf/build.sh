#!/bin/sh
# F16PT_1: tune every F-16 PT (engine, weights, ceiling) + jet landing feel. Usage: build.sh OUTDIR
set -e; R=$(cd "$(dirname "$0")/../../../../.." && pwd); H=$(dirname "$0"); O=${1:-/tmp/f16pt}; mkdir -p "$O/sc"
while read n f e fu m a c; do node "$H/f16_perf.cjs" "$R/$f" "$O/$n.tmp" $e $fu $m $a $c
  node "$R/tools/shgen/env_land_feel.cjs" "$O/$n.tmp" "$O/$n.PT" >/dev/null; rm "$O/$n.tmp"; done < "$H/specs.txt"
python3 "$R/tools/pt_envfix.py" check "$O"/*.PT "$O"/sc/*.PT; python3 "$R/tools/pt_gun_check.py" "$O"/*.PT "$O"/sc/*.PT
