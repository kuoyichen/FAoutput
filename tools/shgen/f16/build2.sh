#!/bin/sh
# F16_2: Kuoyi's hand-edited F16.SH (src/F16_kuoyi.SH, md5 5eac05a8) + check fixes + gear 6 shorter + smaller canopy (f16k_fix.py),
#        renormal, .reloc padding trimmed.   usage: sh build2.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); F15=$H/../f15; T=$(mktemp -d); K=$H/src/F16_kuoyi.SH
node $F15/vexp.cjs $K $T/v.json; node $F15/fexp.cjs $K $T/fk.json
python3 $H/f16k_fix.py $T/v.json $T/fk.json $T/map.json
node $F15/apply.cjs $K $T/map.json $T/a.SH >/dev/null
node $F15/fexp.cjs $T/a.SH $T/fa.json
python3 $H/f16k_fix.py --uv $T/a.SH $T/fa.json $T/b.SH $T/fk.json
node $F15/renorm_all.cjs $T/b.SH $T/c.SH | tail -1
python3 -c "import sys; sys.path.insert(0,'$H/..'); from f18_gear import shrink_reloc; open('$1','wb').write(shrink_reloc(open('$T/c.SH','rb').read()))"
md5sum $1; ls -l $1
# F16_3: split the 8 twisted faces Kuoyi's point moves created (nozzle sides, stabilator tips), static sh_crashfix filtered
if [ -n "$TWIST" ]; then python3 $H/twist8.py $1 $1; md5sum $1; ls -l $1; fi
