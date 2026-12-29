#!/usr/bin/env python3
"""Re-apply Kuoyi's hand edits of an SH onto a rebuilt one (F16XL_6: the XL stores block grew, so his F16XL_kuoyi1.SH
edits - body vertices / normals before the stores block, leading-edge tables after it - must move to the new build).
OLD = the build he edited (build_xl.sh output = F16XL_2, md5 76cfd3b0), ED = his edited file, NEW = the rebuilt file.
Every byte run that differs OLD -> ED is written into NEW at the offset where its surrounding OLD bytes (24 before, 24
after) are found again: same offset (before the stores block) or shifted by the CODE growth (after it).
usage: python3 f16xl_replay.py OLD.SH ED.SH NEW.SH OUT.SH"""
import sys
old, ed, new = (open(p, 'rb').read() for p in sys.argv[1:4])
assert len(old) == len(ed)
diff = [i for i in range(len(old)) if old[i] != ed[i]]
runs, s = [], None
for i in diff:
    if s is None or i > p + 8:
        if s is not None: runs.append((s, p + 1))
        s = i
    p = i
if s is not None: runs.append((s, p + 1))
out = bytearray(new); C = 24
deltas = sorted({0, len(new) - len(old)})
cand = None; moved = {}
for a, b in runs:
    pre, post = old[a - C:a], old[b:b + C]
    hit = None
    for dl in ([cand] if cand is not None else []) + list(range(0, 0x3000)):
        if new[a - C + dl:a + dl] == pre and new[b + dl:b + C + dl] == post and new[a + dl:b + dl] == old[a:b]:
            hit = dl; break
    assert hit is not None, ('run not found', hex(a), hex(b))
    if hit: cand = hit
    out[a + hit:b + hit] = ed[a:b]; moved[hit] = moved.get(hit, 0) + 1
open(sys.argv[4], 'wb').write(out)
print('runs', len(runs), 'bytes', len(diff), 'by shift', {hex(k): v for k, v in moved.items()})
