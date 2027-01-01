#!/usr/bin/env python3
"""Prepare the factory Nimitz SHs (FA_2.LIB, = repo SH/NIMZ*.SH) for CVN70 before the wake / wires / rough-sea tools.

  hull   NIMZ.SH   -> texture _cvn70.PIC; the 4 stock arresting wires of the HIGH LOD (BC 9F + 72 line ops, slots 93..100,
                      2 vu above the deck) become colour-only no-ops (BC 9F x3): ship_wires.py draws them instead, at the
                      same ends (WIRE_ENDS), and pulls the caught one into a V. The mid-LOD stock lines stay.
  island NIMZT.SH  -> textures _cvn70t.PIC / _cvn70ta.PIC (damaged island)
  wreck  NIMZ_A.SH -> texture _cvn70_a.PIC
usage: python3 cvn70_stock.py hull|island|wreck IN.SH OUT.SH"""
import re, sys

# stock high-LOD wire ends (x, fwd in SH units), aft-most first = F2 boxes 0x12..0x15 (ship_wires.py --ends order)
WIRE_ENDS = [(-61, -185, 29, -167), (-66, -158, 24, -141), (-72, -130, 18, -113), (-77, -102, 13, -85)]
WIRE_OPS = (0xffb, 0x1001, 0x1007, 0x100d)          # CODE offsets of `BC 9F 72 00 <slot*8>` in the stock NIMZ.SH
CODE = 0x400
TEX = {'hull': {'_nimz.PIC': '_cvn70.PIC'}, 'island': {'_nimzt.PIC': '_cvn70t.PIC', '_nimzt_a.PIC': '_cvn70ta.PIC'},
       'wreck': {'_nimz_a.PIC': '_cvn70_a.PIC'}}


def retex(d, names):
    for old, new in names.items():
        pat = b'\xe2\x00' + old.encode() + b'\x00'
        assert d.count(pat) == 1, old
        p = d.index(pat)
        assert len(new) <= 13 and not any(d[p + 2 + len(old):p + 16])
        d[p + 2:p + 16] = new.encode().ljust(14, b'\0')


def main(kind, src, dst):
    d = bytearray(open(src, 'rb').read())
    if kind == 'hull':
        for k, a in enumerate(WIRE_OPS):
            assert d[CODE + a:CODE + a + 6] == b'\xbc\x9f\x72\x00' + (0x2e8 + 16 * k).to_bytes(2, 'little'), hex(a)
            d[CODE + a:CODE + a + 6] = b'\xbc\x9f' * 3
    retex(d, TEX[kind])
    open(dst, 'wb').write(d)
    print(dst, kind)


if __name__ == '__main__':
    if sys.argv[1] == 'ends':
        print(';'.join('%d,%d,%d,%d' % w for w in WIRE_ENDS))
    else:
        main(*sys.argv[1:4])
