#!/usr/bin/env python3
"""S3.PT for S3VIK_8+ (Kuoyi 2026-12-28: wing pylons with bombs / Harpoon / torpedoes, opening weapons bay).
From the stock S3.PT text (shape s3vik.SH): object flag 0x1000000 "has a weapons bay" set, hardpoints:
  hp3 / hp4  internal bay, left / right (x -+4, up -13, fwd 22): Mk-46 torpedo (MK46.JT), 1 each; flags $1580 (stock)
  hp5        wing pylons, symmetrical pair (x +-42, up -4, fwd 3): AGM-84D Harpoon (AGM84A.JT) x2,
             flags $1725 = no AA, other stores, tanks, other missiles, active radar, symmetrical, external
  stock hp6 (second x -34 wing station) removed; sensors / ECM hp0-2, hp7-9 unchanged (count 10 -> 9).
usage: s3_pt.py STOCK.PT OUT.PT"""
import re, sys
src, dst = sys.argv[1:3]
raw = open(src, 'rb').read().decode('latin-1'); crlf = '\r\n' in raw
t = raw.replace('\r\n', '\n')
t = t.replace('    dword $2bf3\n', '    dword $1002bf3\n', 1)
t = t.replace('    byte 10\n\tptr hards', '    byte 9\n\tptr hards', 1)
hp = re.split(r'(?=;-------- hardpoint \d+\n)', t)
head, hps = hp[0], hp[1:]
last = hps[-1]; m = last.find('\n:env'); tail = last[m:] if m >= 0 else ''
hps[-1] = last[:m] if m >= 0 else last
def rec(i, fl, x, u, f, name, b1, cnt, b2):
    return (f';-------- hardpoint {i}\n    word ${fl:x}\n    word {x}\n    word {u}\n    word {f}\n' + '    word 0\n' * 4 +
            f'\tptr defaultTypeName{i}\n    byte {b1}\n    word {cnt}\n    byte {b2}\n')
hps[3] = rec(3, 0x1580, -4, -13, 22, None, 17, 1, 3)
hps[4] = rec(4, 0x1580, 4, -13, 22, None, 17, 1, 3)
hps[5] = rec(5, 0x1725, 42, -4, 3, None, 17, 2, 4)
del hps[6]
for i in range(6, len(hps)):
    hps[i] = re.sub(r'hardpoint \d+', f'hardpoint {i}', hps[i], count=1)
    hps[i] = re.sub(r'defaultTypeName\d+', f'defaultTypeName{i}', hps[i], count=1)
t = head + ''.join(hps) + tail
names = dict(re.findall(r':defaultTypeName(\d+)\n\tstring "([^"]*)"', t))
names = {int(k): v for k, v in names.items()}
new = {0: names[0], 1: names[1], 2: names[2], 3: 'MK46.JT', 4: 'MK46.JT', 5: 'AGM84A.JT', 6: names[7], 7: names[8], 8: names[9]}
t = re.sub(r'(:defaultTypeName\d+\n\tstring "[^"]*"\n)+', ''.join(f':defaultTypeName{i}\n\tstring "{v}"\n' for i, v in new.items()), t, count=1)
open(dst, 'wb').write((t.replace('\n', '\r\n') if crlf else t).encode('latin-1'))
print(dst, 'hardpoints', len(hps), new)
