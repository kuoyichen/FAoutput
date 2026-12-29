"""Fall-tank state tables: find `pop esi; add esi, imm32; and edx, M; imul edx, edx, nk` and report the zero table,
how much of it the mask uses, and the free tail."""
import sys, re, struct, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections
def tables(c):
    out = []
    for m in re.finditer(rb'\x5e\x81\xc6(....)\x83\xe2(.)\x6b\xd2(.)', c, re.S):
        here = m.start(); off = struct.unpack('<i', m.group(1))[0]; mask = m.group(2)[0]; nk = m.group(3)[0]
        st = here + off; used = (mask + 1) * nk * 16
        z = st
        while z < len(c) and c[z] == 0: z += 1
        out.append(dict(at=here, mask_at=m.start() + 9, mask=mask, nk=nk, st=st, used=used, zero=z - st))
    return out
if __name__ == '__main__':
    for p in sys.argv[1:]:
        d = open(p, 'rb').read(); pe, opt, secs = pe_sections(d); cd = next(s for s in secs if s['name'] == 'CODE')
        c = d[cd['ro']:cd['ro'] + cd['vs']]
        for t in tables(c): print(os.path.basename(p), len(d), {k: (hex(v) if k in ('at', 'st', 'mask', 'mask_at') else v) for k, v in t.items()})
