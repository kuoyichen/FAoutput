#!/usr/bin/env python3
"""port_wheels.py ORIG.SH HIS.SH TARGET.SH OUT.SH   (2026-12-17, DO335 wheels off their legs after the WWII flap port)

wheel_hook_fix.py re-centres the wheel parts Kuoyi moved as a whole (shortened gear: buffer moved by d, the C4 axle not)
on HIS's own layout.  After port_edits(ORIG, HIS, NEW) the TARGET has a different layout: the moved wheel buffers
come over (vertices = HIS), the C4 axles do not -> spinning wheels orbit the old axle in game.  Here: every part
buffer moved as a whole ORIG -> HIS (moved.cjs) is found in TARGET by its exact vertex data, its vertices go back by
-d and every C4 placing it moves by +d (same parked shape, wheel centred on its axle)."""
import json, os, struct, subprocess, sys, tempfile, collections
HERE = os.path.dirname(os.path.abspath(__file__))
orig, his, src, dst = sys.argv[1:5]
t = tempfile.mktemp(suffix='.json')
subprocess.run(['node', os.path.join(HERE, 'moved.cjs'), orig, his, t], check=True, capture_output=True)
d = json.load(open(t)); os.remove(t)
H = open(his, 'rb').read()[1024:]
B = bytearray(open(src, 'rb').read()); C = 1024
c = collections.defaultdict(list)
for m in d['moved']:
    if m['part']: c[m['o']].append(tuple(b - a for a, b in zip(m['a'], m['b'])))
msg = []
for o, l in c.items():
    n = struct.unpack('<H', H[o + 2:o + 4])[0]
    if not (len(l) == n and len(set(l)) == 1): continue
    dx, df, dz = l[0]
    key = H[o:o + 4] + H[o + 6:o + 6 + 6 * n]
    hits = [i for i in range(C, len(B) - 6 * n) if B[i] == 0x82 and B[i + 1] == 0 and B[i:i + 4] + B[i + 6:i + 6 + 6 * n] == key]
    if not hits: msg.append(f'buf {o} d {(dx, df, dz)} NOT FOUND'); continue
    for O in hits:
        for k in range(n):
            x, y, zz = struct.unpack('<3h', B[O + 6 + 6 * k:O + 12 + 6 * k])
            B[O + 6 + 6 * k:O + 12 + 6 * k] = struct.pack('<3h', x - dx, y - df, zz - dz)
        refs = [i for i in range(C, len(B) - 16) if B[i] == 0xC4 and B[i + 1] == 0 and i + 16 + struct.unpack('<h', B[i + 14:i + 16])[0] == O]
        for I in refs:
            x, u, fw = struct.unpack('<3h', B[I + 2:I + 8]); B[I + 2:I + 8] = struct.pack('<3h', x + dx, u + dz, fw + df)
        msg.append(f'buf {o} -> {O - C:#x} recentred d {(dx, df, dz)}, C4 x{len(refs)}')
open(dst, 'wb').write(B)
print(os.path.basename(dst), '; '.join(msg) or 'no change')
