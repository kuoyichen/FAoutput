#!/bin/sh
# KA-6D tanker (Kuoyi 2026-12-27): build3.sh pipeline with ka6d_stores.py (four wing tanks + centreline only, no TRAM),
# then buddy_pod.py puts the buddy refueling pod + KC-130 style hose on the centreline (hp3, BUDDY.GAS).  Texture = _A6.PIC.
# usage: sh build_ka6d.sh A6_2.SH OUT.SH      (A6_2.SH = project-files a6/A6_kuoyi_check/A6_2/A6_2.SH)
set -e; set -o pipefail 2>/dev/null || true
H=$(cd "$(dirname "$0")" && pwd); S=$(dirname "$H"); T=$(mktemp -d)
python3 "$H/a6_linefix.py" "$1" "$T/l.SH"
python3 "$H/a6_gear.py" "$T/l.SH" "$T/g.SH"
python3 "$H/ka6d_stores.py" "$T/g.SH" "$T/s.SH" | tail -1
python3 "$H/a6_fold.py" "$T/s.SH" "$T/f.SH" | tee "$T/fold.txt" | tail -1
C4=$(sed -n 's/.*panel C4s R 0x\([0-9a-f]*\) L 0x\([0-9a-f]*\),.*/\1,\2/p' "$T/fold.txt")
ROLL=$(sed -n 's/.*roll \([0-9]*\)$/\1/p' "$T/fold.txt")
python3 "$S/stable_part/fold_static.py" "$T/f.SH" "$T/fs.SH" $C4 0 0 $ROLL | tail -1
python3 "$H/a6_ctl.py" "$T/fs.SH" "$T/c.SH" | tail -1
python3 "$H/a6_lodsel.py" "$T/c.SH" "$T/n.SH" | tail -1
# pod built in (no .GAS), at hp3: x -1, store top = a6_stores ATT[3] (-12), centre fwd 10
python3 "$S/buddy_pod.py" "$T/n.SH" "$2" --st 3 --at=-1,-12,10 --always | tail -1
python3 "$S/../sh_empty82_check.py" "$2"
md5sum "$2"; ls -l "$2"
