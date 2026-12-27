#!/bin/sh
# A6_3..A6_6 (Kuoyi 2026-12-26/27): his A6.SH (A6_2 = + 3 twisted faces split + nose slit vertex) -> windscreen line crash
# fix -> 3D gear -> pylons / stores / MER -> wing fold (A6_6) + static spread / folded poses -> stabs + spoilers -> parked
# aircraft use the main LOD.  _A6.PIC: nose wheel mirrored, LAU tube picture.
# usage: sh build3.sh A6_2.SH _A6.PIC OUTDIR
set -e; set -o pipefail 2>/dev/null || true
H=$(cd "$(dirname "$0")" && pwd); S=$(dirname "$H"); T=$(mktemp -d)
python3 "$H/a6_linefix.py" "$1" "$T/l.SH"
python3 "$H/a6_gear.py" "$T/l.SH" "$T/g.SH"
python3 "$H/a6_stores.py" "$T/g.SH" "$T/s.SH" | tail -1
python3 "$H/a6_fold.py" "$T/s.SH" "$T/f.SH" | tee "$T/fold.txt" | tail -1
C4=$(sed -n 's/.*panel C4s R 0x\([0-9a-f]*\) L 0x\([0-9a-f]*\),.*/\1,\2/p' "$T/fold.txt")
ROLL=$(sed -n 's/.*roll \([0-9]*\)$/\1/p' "$T/fold.txt")
python3 "$S/stable_part/fold_static.py" "$T/f.SH" "$T/fs.SH" $C4 0 0 $ROLL | tail -1
python3 "$H/a6_ctl.py" "$T/fs.SH" "$T/c.SH" | tail -1
python3 "$H/a6_lodsel.py" "$T/c.SH" "$3/A6_N.SH" | tail -1
python3 "$H/a6_pic.py" "$2" "$3/_A6.PIC"
python3 "$S/../sh_empty82_check.py" "$3/A6_N.SH"
md5sum "$3/A6_N.SH"; ls -l "$3/A6_N.SH"
# A-6A (A6V.PT, shape a8.SH): same shape, stock A-6A texture
# python3 "$H/a8_skin.py" "$3/A6.SH" PIC/_A8.PIC "$3"
# A6_10..A6_12 (Kuoyi 2026-12-27): TRAM turret under the nose, after the build: python3 "$H/a6_tram.py" A6_N.SH A6_12.SH (A8.SH from A6_N.SH without it)
