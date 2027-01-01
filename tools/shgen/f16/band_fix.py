# band_fix.py IN.SH OUT.SH (2026-12-30, Kuoyi F16I ground external-view crash, dumps 6556/7020): the MK-84 store's yellow band
# face (5 corners 0x21E 0x21F 0x221 0x222 0x223, concave at 0x223) drove FA's flat filler 0x4C6ECC into its negative-span
# stack leak. Same-length fix like fuze_fix.py drop: corner 0x223 removed, rest of the part moved up 2 bytes.
# drop corner 0x223 from the MK-84 yellow band 5-gon (concave -> FA filler crash, F16I dumps 6556/7020)
import sys, struct
sys.path.insert(0, '/home/user/FAoutput/tools/shgen')
from sh_subdivide import pe_sections, parse_face
import fuze_fix as F
src, dst = sys.argv[1], sys.argv[2]
d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(d)
code = next(s for s in secs if s['name'] == 'CODE')
c = bytearray(d[code['ro']:code['ro'] + code['vs']])
pat = bytes.fromhex('fc6106a400c852c852bd3301fd0b051e021f02210222022302')
hits = []; o = 0
while True:
    o = c.find(pat, o)
    if o < 0: break
    hits.append(o); o += 1
assert hits, 'face not found'
for p in sorted(hits, reverse=True):
    f = parse_face(c, p); assert f and f['n'] == 5 and f['end'] == p + len(pat), f
    end = F.part_end(c, f['end']); assert end is not None, 'part not plain faces'
    new = bytearray(pat[:-2]); new[14] = 4                       # count 5 -> 4, last index (0x223) removed
    assert parse_face(bytes(new) + b'\0\0', 0)['n'] == 4
    body = bytes(c[f['end']:end + 2])
    c[p:end + 2] = bytes(new) + body + b'\x00\x00'
    assert len(c) == code['vs']
    print(src, 'fixed face at CODE+0x%x (file 0x%x), part end 0x%x' % (p, p + code['ro'], end + code['ro']))
d[code['ro']:code['ro'] + code['vs']] = c
open(dst, 'wb').write(d)
