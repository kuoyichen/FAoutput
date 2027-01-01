#!/bin/sh
# F16_9 = F16_8 (build8.sh) + moving surfaces (f16_ctl.py: all-moving stabs, continuous flaperons + rudder).  usage: sh build9.sh OUT.SH
set -e
H=$(cd "$(dirname "$0")" && pwd); T=$(mktemp -d)
sh $H/build8.sh $T/f8.SH >/dev/null
python3 $H/f16_ctl.py $T/f8.SH $1
md5sum $1; ls -l $1
