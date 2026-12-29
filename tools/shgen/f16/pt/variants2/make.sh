#!/bin/sh
# F-16 variants 2 PTs: make_pts.py (layout/names/loadout) -> ../perf/f16_perf.cjs -> env_land_feel.cjs. usage: make.sh OUTDIR
set -e; H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../../../.." && pwd); O=${1:-/tmp/f16v2}; mkdir -p "$O/raw"
python3 "$H/make_pts.py" "$R" "$O/raw"
while read n e fu m a c; do node "$H/../perf/f16_perf.cjs" "$O/raw/$n.PT" "$O/$n.tmp" $e $fu $m $a $c
  node "$R/tools/shgen/env_land_feel.cjs" "$O/$n.tmp" "$O/$n.PT" >/dev/null; rm "$O/$n.tmp"; done < "$H/specs.txt"
rm -r "$O/raw"; python3 "$R/tools/pt_envfix.py" check "$O"/*.PT; python3 "$R/tools/pt_gun_check.py" "$O"/*.PT
