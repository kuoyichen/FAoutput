# AW-24: wheels on the ground. Resting height = surface - F2 bbox ymin, so ymin must equal the wheel bottom.
# nose wheel bottom = C4 up -6 + local -4 = -10; main C4 up -5 -> -6 so mains also touch at -10.
import sys, struct; sys.path.insert(0, '/tmp/aw')
from reasm import code_of
src, dst = sys.argv[1], sys.argv[2]
d = bytearray(open(src, 'rb').read()); pe, secs, co, c = code_of(bytes(d)); co = co['ro']
n = 0
for x in (16, -16):
    pat = b'\xc4\x00' + struct.pack('<3h', x, -5, -5); k = c.find(pat)
    while k >= 0:
        struct.pack_into('<h', d, co + k + 4, -6); n += 1; k = c.find(pat, k + 1)
assert n == 4, n
t = 0x12 + struct.unpack_from('<h', c, 0x10)[0]
assert struct.unpack_from('<h', c, t + 8)[0] == -14
struct.pack_into('<h', d, co + t + 8, -10)
open(dst, 'wb').write(d); print('main C4 x4 -> up -6, F2 ymin -14 -> -10')
