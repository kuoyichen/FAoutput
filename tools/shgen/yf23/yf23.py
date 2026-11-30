#!/usr/bin/env python3
"""YF-23 build on the F-22 pipeline: f22_outline -> yf23_outline (diamond wing, V-tails) -> grow CODE -> 3D gear
-> AB flame -> stores -> gear order.  No F-22 top camo (the YF-23 prototype is plain grey).
Usage: python3 yf23.py ATF.SH _ATF.PIC out.SH out.PIC
"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'f22')): sys.path.insert(0, p)
import f22_outline, f22_gear, f22_ab, f22_stores
import yf23_outline
from f18g_growler import grow_vas
from sh_subdivide import pe_sections

GROW = 0x3000


def build(src, pb):
    t1 = tempfile.mktemp(suffix='.SH'); t2 = tempfile.mktemp(suffix='.SH')
    f22_outline.main(src, t1); yf23_outline.main(t1, t2)
    d = open(t2, 'rb').read(); os.remove(t1); os.remove(t2)
    d = grow_vas(d, GROW)
    d = f22_gear.add_gear(d, pb)
    d = f22_ab.add_ab(d, pb)
    d = f22_stores.make(d)
    d = f22_gear.gear_order(d)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] <= nxt, 'CODE overlaps .idata'
    assert len(d) < 65536
    return d


if __name__ == '__main__':
    src, psrc, dst, pdst = sys.argv[1:5]
    pb = bytearray(open(psrc, 'rb').read())
    out = build(src, pb)
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print('wrote', dst, len(out))
