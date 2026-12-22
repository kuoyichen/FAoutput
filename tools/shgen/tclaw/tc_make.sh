#!/bin/sh
# TCS Tiger's Claw CV-07 (flying carrier): every file from scratch.  usage: sh tc_make.sh OUTDIR
# needs: python3 numpy pillow keystone-engine capstone unicorn shapely, node (checks)
set -e
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); D=${1:-/tmp/tcb}
mkdir -p "$D"
python3 $H/tc_pic.py $R/PIC/_TICON.PIC $D/_TCLAW.PIC
TC_WRECK=A python3 $H/tc_pic.py $R/PIC/_TICON.PIC $D/_TCLAW_A.PIC
python3 $H/tc_build.py $R/SH/WASP.SH $D/TCLAW0.SH                    # model, 3 LODs, F2 carrier table
python3 $H/tc_wires.py $D/TCLAW0.SH $D/TCLAW.SH                      # + drawn arresting wires + JBD
for w in A B C D; do TC_WRECK=$w python3 $H/tc_build.py $R/SH/WASP.SH $D/TCLAW_$w.SH; done
python3 $R/tools/shgen/ww2auto/shadow_sh.py $D/TCLAW.SH $D/TCLAW_S.SH --shift 10
python3 $H/tc_pt.py $R/PT/KC135.PT $D/TCLAW.PT
rm -f $D/TCLAW0.SH
# checks
python3 $R/tools/sh_empty82_check.py $D/TCLAW*.SH
python3 $R/tools/pt_envfix.py check $D/TCLAW.PT
python3 $H/tc_jbd_emu.py $D/TCLAW.SH 0 3000 2000 | tail -1
