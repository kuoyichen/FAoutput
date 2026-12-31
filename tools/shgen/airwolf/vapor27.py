"""AW-27 (Kuoyi 2026-12-31 "機砲後方加上高G白線"): FA's own high-G vapour lines from the rear of the gun pods.
AW26 has no CE block and no D0 ops (HOKUT header): ce_insert (CE at CODE+0x12) -> CE points (+-20, up -1, fwd -3)
= rear end of the 3-barrel guns (verts 554-573 / 578-597) -> vapor_ops v2 (D0 00 00/01 00 after the header A6)."""
import sys, struct, subprocess, os
sys.path.insert(0, '/home/user/rel/tools/shgen')
from sh_subdivide import pe_sections
E = '/home/user/rel/tools/shgen/ww2auto/editcheck'
src, dst = sys.argv[1:3]; t = dst + '.tmp'
subprocess.run(['python3', E + '/ce_insert.py', src, t], check=True)
b = bytearray(open(t, 'rb').read())
co = next(s for s in pe_sections(b)[2] if s['name'] == 'CODE'); p = co['ro'] + 0x14
for off, sx in ((0x0E, -1), (0x1A, 1)): struct.pack_into('<3i', b, p + off, sx * 20 * 256, -256, -3 * 256)
open(t, 'wb').write(b)
subprocess.run(['python3', E + '/vapor_ops.py', t, dst], check=True); os.remove(t)
