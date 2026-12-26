#!/bin/bash
# CVN70 (Kuoyi 2026-12-26): the FACTORY Nimitz (NIMZ / NIMZT / NIMZ_A, really CVN-69) with only two new features and a new number:
#   * drawn arresting wires that bend into a V on the caught wire (ship_wires.py, needs FA.EXE r15+; stock lines of the high LOD removed)
#   * rough-sea motion from the mission wind (sea_build.py W12 settings, the CVN68 release: hull pitch/roll + level wake;
#     island MODE=deck so the island, catapult officer, tractors and parked planes follow the deck)
#   * deck crew like CVN68 (ship_crew.py: sprites drawn by the hull, cells added to the hull PIC; Kuoyi 2026-12-26)
#   * hull number 70 on the bow deck (Kuoyi's strip) and on the island; wreck CVN70_A.SH sinks (ship_sink)
# No hangar, FLOLS, elevators or JBDs (= the factory ship). Usage: bash cvn70_make.sh <N> -> /mnt/project-files/cvn70/v<N>/
set -e -o pipefail
H=$(cd "$(dirname "$0")" && pwd); S=$H/..; R=$H/../../..
N=${1:-1}; T=/tmp/cvn70_make; rm -rf $T; mkdir -p $T/fac $T/out
python3 $R/tools/falib.py unpack $R/Lib_factory/FA_2.LIB $T/fac > /dev/null
for f in NIMZ.SH NIMZT.SH NIMZ_A.SH; do cmp -s $T/fac/$f $R/SH/$f || { echo "repo SH/$f is not the factory file"; exit 1; }; done
# textures first (the hull adds the deck crew cells to its PIC)
python3 $H/cvn70_pic.py $T/fac $T/out > /dev/null
# hull
python3 $H/cvn70_stock.py hull $T/fac/NIMZ.SH $T/h0.SH
python3 $S/ship_wake/wake_curve.py $T/h0.SH $T/wk $N > $T/wake.log 2>&1 || { tail $T/wake.log; exit 1; }
python3 $S/ship_crew/ship_crew.py $T/wk/H0.SH $T/h1.SH $T/out/_CVN70.PIC $T/out/_CVN70.PIC _cvn70.PIC 63 $H/cvn70_crew.py --ends "$(python3 $H/cvn70_stock.py ends)" | tail -1
python3 $S/rough_sea/sea_build.py $T/h1.SH $T/out/CVN70.SH EB=140,123,-440,560
# island (FA spawns ~CVN70T.OT at the stock Nimitz island spot)
python3 $H/cvn70_stock.py island $T/fac/NIMZT.SH $T/t0.SH
python3 $S/rough_sea/sea_build.py $T/t0.SH $T/out/CVN70T.SH MODE=deck BX=540 ZMIN=-1400 ZMAX=2150 AYMIN=150 AYMAX=360 LDECK=252 BOW0=1500 BOW1=2000
# wreck
python3 $H/cvn70_stock.py wreck $T/fac/NIMZ_A.SH $T/CVN70_A.SH
python3 $S/ship_sink/sink_build.py $T/CVN70_A.SH $T/sink 1 > /dev/null && cp $T/sink/CVN70_A.SH $T/out/
# textures, NT, OT
python3 $H/cvn70_nt.py $R/NT/NIMZ.NT $T/fac/~NIMZT.OT $T/out > /dev/null
cp $T/wk/_WAKE.PIC $T/out/
# checks
python3 $R/tools/nt_check.py $T/out/CVN70.NT | tail -1
python3 $R/tools/sh_empty82_check.py $T/out/CVN70.SH $T/out/CVN70T.SH $T/out/CVN70_A.SH | tail -1
(cd $R && for f in CVN70.SH CVN70T.SH CVN70_A.SH; do node tools/test_sh_flow.cjs $T/out/$f | tail -1; done)
(cd $S/rough_sea && python3 -I sea_emu.py $T/out/CVN70.SH | tail -1 && NEXT=0x1E python3 -I deck_emu.py $T/out/CVN70T.SH | tail -1)
for f in $T/out/*.SH; do s=$(stat -c %s $f); [ $s -lt 65024 ] || { echo "$f too big ($s)"; exit 1; }; done
D=/mnt/project-files/cvn70/v$N; rm -rf $D; mkdir -p $D; cp $T/out/* $D/
md5sum $D/*
