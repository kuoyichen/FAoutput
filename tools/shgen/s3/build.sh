#!/bin/bash
# S-3 Viking (S3VIK.SH) from the stock E-2C (Kuoyi 2026-12-27).  Scripts use the work dir /tmp/e2c (E2C pipeline).
# Needs: stock E2C.SH from Lib_factory/FA_2.LIB (falib unpack), node, python3 + capstone keystone-engine.
# Output /tmp/e2c/fs.SH = S3VIK_n.SH + _S3V.PIC (v2: own texture = _E2C.PIC + borrowed A310/A-10 pictures).
# v2 (Kuoyi 2026-12-27): his hand edits (kedit.py), A310 engines + A-10 fan (s3_engine.py), F-18 style main legs.  Previews: tools/fa_render (unicorn).
set -e
export PYTHONPATH=$(cd "$(dirname "$0")/.." && pwd)
R=$(cd "$(dirname "$0")/../../.." && pwd); S=$R/tools/shgen/s3; W=${W:-/tmp/s3work}
mkdir -p $W; ln -sfn $W /tmp/e2c; cd $W
cp $S/*.py $S/*.cjs $S/*.json . ; cp $R/tools/sh_editor_core.js core.cjs; cp $R/tools/shgen/sh_subdivide.py .
[ -f stock.SH ] || { python3 $R/tools/falib.py unpack $R/Lib_factory/FA_2.LIB fa2 >/dev/null; cp fa2/E2C.SH stock.SH; }
cp stock.SH E2C.SH
python3 sh_scale2.py E2C.SH s1.SH 2                       # x2 coords, then shift 9 -> 8 (10 units / m)
python3 -c "
from shlib import *
d,ro,vs,c,ops=load('s1.SH'); struct.pack_into('<h',c,6,8); d[ro:ro+vs]=c; open('s1.SH','wb').write(d)"
node vexp.cjs s1.SH s1v.json; node fexp.cjs s1.SH s1f.json
python3 morph.py s1v.json map.json; python3 kedit.py apply s1v.json map.json; python3 kedit.py apply s1v.json map.json kedit2.json; node apply.cjs s1.SH map.json m.SH; node fexp.cjs m.SH mf.json
python3 bbox.py
python3 final_s3.py m.SH f.SH                              # header / 6C / gear C4 / BSP planes
python3 skip.py f.SH g.SH                                  # drop rotodome, its pylon, outer + left fins, prop discs
python3 grow.py g.SH g2.SH 0x4000
python3 lod1fin.py g2.SH g3.SH                             # LOD1 fin
python3 e2c_gear.py g3.SH h.SH | tail -1                   # 3D gear (E2C_5 method), mains at the fuselage sides
L=$(python3 $S/s3_fold.py h.SH fold0.SH | tail -1); echo "$L"
Wc=$(echo "$L" | sed 's/.*fold_static: \([0-9a-f,]*\) .*/\1/'); FL=$(echo "$L" | sed 's/.*FS_LEFT=//')
Rr=$(echo "$L" | sed 's/.*fold_static: [0-9a-f,]* 0 0 \(-*[0-9]*\).*/\1/')
node fexp.cjs $R/SH/A310.SH a310f.json; node fexp.cjs $R/SH/A10.SH a10f.json
python3 s3_engine.py fold0.SH fe.SH a310f.json a10f.json h.SH | tail -1   # v2: A310 (P-8) engines + pylons, A-10 fan
python3 s3_pic.py $R/PIC/_E2C.PIC $R/PIC/_A10.PIC $R/PIC/_A310.PIC s3v_band.json _S3V.PIC
python3 tailfin.py fe.SH fe2.SH                          # v7: fin vs body by the plane up 8 (S3_FIN=T: v6 halves)
FS_LEFT=$FL python3 $R/tools/shgen/stable_part/fold_static.py fe2.SH fs0.SH $Wc 0 0 $Rr | tail -1
python3 cap_skip.py fs0.SH fs.SH fold_caps.json          # v6: spread panels without their root caps
python3 crackfill.py fs.SH fc.SH | tail -1               # v7: fill the open crack triangles (wing root, tail)
python3 $S/s3_stores.py fc.SH st.SH | tail -1                # v8: wing pylons + stores (Harpoon / Mk-82 / Mk-46 / tank), bay slots
python3 $S/s3_bay.py st.SH bay.SH | tail -1                  # v8: opening split weapons bay (_PLbayOpen), bay stores
python3 $S/s3_ctl.py bay.SH ctl.SH | tail -1                # v9: elevators, rudder, ailerons (hook method, static at neutral)
cp $S/S3_kuoyi.PT S3.PT                                       # v11: Kuoyi's own S3.PT (hp3 bay MK46 x2, hp4 wing AGM84A pair); s3_pt.py = the v8 one
md5sum fs.SH fc.SH bay.SH ctl.SH
