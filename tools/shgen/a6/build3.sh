#!/bin/sh
# A6_3/A6_4 (Kuoyi 2026-12-26/27; A6_4 = MER without rack beam): his A6.SH (A6_2 = + 3 twisted faces split + nose slit vertex) -> windscreen line crash fix ->
# 3D gear -> pylons / stores / MER -> stabs + spoilers.  _A6.PIC: nose wheel mirrored, LAU tube picture.
# usage: sh build3.sh A6_2.SH _A6.PIC OUTDIR
set -e
H=$(dirname "$0"); T=$(mktemp -d)
python3 "$H/a6_linefix.py" "$1" "$T/l.SH"
python3 "$H/a6_gear.py" "$T/l.SH" "$T/g.SH"
python3 "$H/a6_stores.py" "$T/g.SH" "$T/s.SH" | tail -1
python3 "$H/a6_ctl.py" "$T/s.SH" "$3/A6_N.SH" | tail -1
python3 "$H/a6_pic.py" "$2" "$3/_A6.PIC"
python3 "$(dirname "$H")/../sh_empty82_check.py" "$3/A6_N.SH"
