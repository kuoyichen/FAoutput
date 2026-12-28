#!/bin/sh
# F16_29 (Kuoyi 2026-12-29 "先清F16.SH原始的"): F16_28 (build13.sh) with its dead bytes removed by
# remove_dead/tools/shcompact.py (holes closed, every rel16 / x86 / .reloc reference fixed); verify.py: same x86 traces and
# identical draw lists.   usage: sh build29.sh OUT.SH OUT.PIC
set -e
H=$(cd "$(dirname "$0")" && pwd); RD=$H/../../../remove_dead/tools; T=$(mktemp -d)
sh $H/build13.sh $T/f28.SH $2 >/dev/null
python3 $RD/shcompact.py $T/f28.SH $1
python3 $RD/verify.py $T/f28.SH $1 | tail -1
rm -rf $T
md5sum $1 $2; ls -l $1
