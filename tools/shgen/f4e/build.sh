#!/bin/sh
# F-4E from the F4J chain: sh tools/shgen/f4e/build.sh [F4J_4.SH] [OUT.SH]
# F4J_4.SH = the approved F4J shape before stores (project files f4phantom/F4J_4). Texture = own _F4E.PIC, written
# next to OUT as OUT.PIC (PIC/_F4J.PIC with its flame frames + the nose skin block of f4e_pic.py).
set -e
IN=${1:-/mnt/project-files/f4phantom/F4J_4/F4J_4.SH}; OUT=${2:-/tmp/f4e/F4E.SH}
cd "$(dirname "$0")/.."; T=$(mktemp -d)
node f4e/f4e_base.cjs "$IN" $T/e0.SH
python3 f4e/f4e_stores.py $T/e0.SH $T/e1.SH | tail -1
python3 f4j_flame.py $T/e1.SH ../../PIC/_F4J.PIC $T/e2.SH $T/e2.PIC | tail -1
cmp -s $T/e2.PIC ../../PIC/_F4J.PIC || echo 'WARNING: flame frames differ from PIC/_F4J.PIC'
python3 f4j_gear.py $T/e2.SH $T/e3.SH | tail -1
# long-nose F-4s: no wing fold (Kuoyi 2026-12-25): fold angle 0, panels never leave the stock BSP
FOLD_DEG=0 FOLD_ON=9999 python3 f4j_ctl.py $T/e3.SH $T/e3b.SH | tail -1
python3 f4j_flame_order.py $T/e3b.SH $T/e4.SH | tail -1
mkdir -p "$(dirname "$OUT")"; python3 f4e/f4e_texname.py $T/e4.SH "$OUT"
python3 f4e/f4e_pic.py $T/e2.PIC "${OUT%.SH}.PIC"
python3 ../sh_empty82_check.py "$OUT" | tail -1
rm -rf $T
