#!/usr/bin/env python3
"""Lower F-14 store stations (C4 'up' word) so the weapons hang below the
intake / tunnel skin instead of sinking into it (FA draws a store after the
body, so a sunk store shows through the skin).

usage: f14_store_drop.py IN.SH OUT.SH [tunnel=N] [intake=N] [glove=N]
  tunnel: stations (+-4/5, -7, -4), (+-5, -7, -7) and (+-4/5, -6, 36)  (Phoenix/Sparrow under the tunnel)
  intake: stations (+-16, -10, 19)                       (under the intakes)
  glove : stations (+-28, -6, 18)                        (glove pylon lower rail)
Every weapon type has its own C4 record per station; all are moved.
"""
import struct, sys

GROUPS = {
    'tunnel': [(x, -7, -4) for x in (-5, -4, 4, 5)] + [(-5, -7, -7), (5, -7, -7)] + [(x, -6, 36) for x in (-5, -4, 4, 5)],
    'intake': [(-16, -10, 19), (16, -10, 19)],
    'glove': [(-28, -6, 18), (28, -6, 18)],
}

def drop(d, amounts):
    d = bytearray(d); n = {}
    want = {}
    for g, a in amounts.items():
        for p in GROUPS[g]:
            want[p] = (g, a)
    i = 0
    while True:
        i = d.find(b'\xc4\x00', i)
        if i < 0: break
        p = struct.unpack('<3h', d[i+2:i+8])
        # station C4 records: pos then zero rotation (6 bytes)
        if p in want and d[i+8:i+14] == bytes(6):
            g, a = want[p]
            struct.pack_into('<h', d, i+4, p[1] - a)
            n[g] = n.get(g, 0) + 1
            i += 16; continue
        i += 1
    return bytes(d), n

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    am = {k: int(v) for k, v in (a.split('=') for a in sys.argv[3:])}
    out, n = drop(open(src, 'rb').read(), am)
    open(dst, 'wb').write(out)
    print(dst, n)
