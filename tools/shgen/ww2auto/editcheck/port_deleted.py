#!/usr/bin/env python3
"""port_deleted.py ORIG.SH HIS.SH NEW.SH TARGET.SH OUT.SH   (2026-12-17, WWII flaps: KI45 crew-divider plates)
port_edits.py carries Kuoyi's MOVED vertices only.  In the SH Editor he also DELETES faces (the FC face record becomes
`38 rel16` + 1E filler).  Find those records in ORIG (same size as HIS), find the byte-identical face record in NEW
(a rebuild of the same geometry, e.g. with flaps; same vertex slots) and delete it the same way in TARGET (= NEW after
port_edits / renormal / zero_area_fix, same record offsets as NEW) -> OUT.  Records not found are listed."""
import sys
o, h, n, tg, out = sys.argv[1:6]
O, Hb, N = open(o, 'rb').read(), open(h, 'rb').read(), open(n, 'rb').read(); T = bytearray(open(tg, 'rb').read())
dele = [i for i in range(len(O)-4) if O[i] == 0xFC and Hb[i] == 0x38 and Hb[i+3] == 0x1E]
done = miss = 0
for i in dele:
    L = 3 + int.from_bytes(Hb[i+1:i+3], 'little'); rec = O[i:i+L]
    hits = []; k = N.find(rec)
    while k >= 0: hits.append(k); k = N.find(rec, k+1)
    # the normal may have been recomputed in TARGET: match the record in NEW, write the jump in TARGET at that offset
    if len(hits) != 1: miss += 1; print('  face at 0x%x: %d matches in NEW' % (i, len(hits))); continue
    m = hits[0]; T[m:m+L] = b'\x38' + (L-3).to_bytes(2, 'little') + b'\x1e' * (L-3); done += 1
print('his deleted faces %d; deleted in target %d, not found %d -> %s' % (len(dele), done, miss, out))
open(out, 'wb').write(T)
