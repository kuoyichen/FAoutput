#!/bin/bash
# CVN64 (Kuoyi 2026-12-26): USS Constellation CV-64 from the FACTORY Kitty Hawk (KITT / KITTT / KITT_A, CV-63) with
#   * drawn arresting wires that bend into a V on the caught wire (ship_wires.py, needs FA.EXE r15+; stock lines of the
#     high LOD removed)
#   * rough-sea motion from the mission wind (sea_build.py, CVN70 settings scaled to the Kitty deck; island MODE=deck so
#     the island, catapult officer, tractors and parked planes follow the deck)
#   * deck crew like CVN68 (ship_crew.py: sprites drawn by the hull, cells added to the hull PIC; Kuoyi 2026-12-26)
#   * hull number 64 on the bow deck (Kuoyi's strip 60..67) and on the island (his number sheet); wreck CVN64_A.SH sinks
# File name CVN64 (not CV64): FA.EXE r15+ spawns island / crew / tractors only for nimz.NT and cvnNN.NT. The island is
# spawned at the Nimitz spot, so CVN64T.SH is the stock island moved back to the Kitty spot (sh_shift.py).
# Usage: bash cvn64_make.sh <N> -> /mnt/project-files/cvn64/v<N>/
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); S=$H/..; R=$H/../../..
N=${1:-1}; T=/tmp/cvn64_make; rm -rf $T; mkdir -p $T/fac $T/out
python3 $R/tools/falib.py unpack $R/Lib_factory/FA_2.LIB $T/fac > /dev/null
for f in KITT.SH KITTT.SH KITT_A.SH; do cmp -s $T/fac/$f $R/SH/$f || { echo "repo SH/$f is not the factory file"; exit 1; }; done
# textures first (the hull adds the deck crew cells to its PIC)
python3 -W ignore $H/cvn64_pic.py $T/fac $T/out > /dev/null
# hull
python3 $H/cvn64_stock.py hull $T/fac/KITT.SH $T/h0.SH
python3 $S/ship_wake/wake_curve.py $T/h0.SH $T/wk $N > $T/wake.log 2>&1 || { tail $T/wake.log; exit 1; }
python3 $S/ship_crew/ship_crew.py $T/wk/H0.SH $T/h1.SH $T/out/_CVN64.PIC $T/out/_CVN64.PIC _cvn64.PIC 58 $H/cvn64_crew.py --ends "$(python3 $H/cvn64_stock.py ends)" | tail -1
python3 $S/rough_sea/sea_build.py $T/h1.SH $T/out/CVN64.SH EB=116,118,-527,473
# island (moved to the Kitty spot, then the deck-follow code)
python3 $H/cvn64_stock.py island $T/fac/KITTT.SH $T/t0.SH
python3 $S/rough_sea/sea_build.py $T/t0.SH $T/out/CVN64T.SH MODE=deck BX=450 ZMIN=-1750 ZMAX=1800 AYMIN=150 AYMAX=340 LDECK=232 BOW0=1150 BOW1=1650
# wreck
python3 $H/cvn64_stock.py wreck $T/fac/KITT_A.SH $T/CVN64_A.SH
python3 $S/ship_sink/sink_build.py $T/CVN64_A.SH $T/sink 1 > /dev/null && cp $T/sink/CVN64_A.SH $T/out/
# textures, NT, OT
python3 $H/cvn64_nt.py $R/NT/KITT.NT $T/fac/~KITTT.OT $T/out > /dev/null
cp $T/wk/_WAKE.PIC $T/out/
# checks
python3 $R/tools/nt_check.py $T/out/CVN64.NT | tail -1
python3 $R/tools/sh_empty82_check.py $T/out/CVN64.SH $T/out/CVN64T.SH $T/out/CVN64_A.SH | tail -1
(cd $R && for f in CVN64.SH CVN64T.SH CVN64_A.SH; do node tools/test_sh_flow.cjs $T/out/$f | tail -1; done)
(cd $S/rough_sea && python3 -I sea_emu.py $T/out/CVN64.SH | tail -1 && NEXT=0x1E python3 -I deck_emu.py $T/out/CVN64T.SH | tail -1 \
  && ZW=0 EYEU=69 EBF1=473 python3 -I wake_emu.py $T/out/CVN64.SH $T/h1.SH | tail -1)
for f in $T/out/*.SH; do s=$(stat -c %s $f); [ $s -lt 65024 ] || { echo "$f too big ($s)"; exit 1; }; done
D=/mnt/project-files/cvn64/v$N; rm -rf $D; mkdir -p $D; cp $T/out/* $D/
md5sum $D/*
