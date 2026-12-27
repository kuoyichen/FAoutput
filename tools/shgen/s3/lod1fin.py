"""S-3: LOD1 keeps one inner E-2 fin (faces 0x5dd6/0x5dea) as the S-3 fin.  Its root vertices are shared with the
tailplane, so the two faces are jumped to a new block: 82 with the 5 fin points (x 0, model coords) in free slots
240..244 (the LOD1 gear buffer loads there only later), the two faces with those slots + x normals, 38 back."""
import sys, struct
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
import morph as MO
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
A, B, END = 0x5dd6, 0x5dea, 0x5dfe
OLD = {85: (-72, 10), 86: (-84, 10), 90: (-88, 30), 91: (-78, 30), 92: (-88, 12)}
NEW = {85: 240, 86: 241, 90: 242, 91: 243, 92: 244}
d = bytearray(open(sys.argv[1], 'rb').read())
pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
c = bytearray(d[code['ro']:code['ro'] + code['vs']])
tail = bytes(c).find(SIG)
assert c[A] == 0xFC and c[B] == 0xFC and c[END] == 0x1E
blk = bytearray(struct.pack('<BBHH', 0x82, 0, 5, 240 * 8))
for s in sorted(NEW):
    y, z = MO.fin_map(*OLD[s]); blk += struct.pack('<3h', 0, round(y), round(z))
for p, nx in ((A, -32767), (B, 32767)):
    f = bytearray(c[p:p + 20])
    struct.pack_into('<3h', f, 5, nx, 0, 0); struct.pack_into('<3b', f, 11, 0, 25, -65)
    for k in range(5): f[15 + k] = NEW[f[15 + k]]
    blk += f
o = tail + len(blk); blk += b'\x38' + struct.pack('<h', END - (o + 3))
c[A:A + 3] = b'\x38' + struct.pack('<h', tail - (A + 3))
out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
open(sys.argv[2], 'wb').write(out); print('lod1 fin block', len(blk), 'B at', hex(tail))
