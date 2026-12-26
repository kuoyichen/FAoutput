#!/usr/bin/env python3
"""Prepare the factory Kitty Hawk SHs (FA_2.LIB, = repo SH/KITT*.SH) for CVN64 before the wake / wires / rough-sea tools.

  hull   KITT.SH   -> texture _cvn64.PIC; the 4 stock arresting wires of the HIGH LOD (BC 9F + 72 line ops: slot 14 in the
                      stern group, slots 177/179/181 in the waist group) become colour-only no-ops (BC 9F x3): ship_wires.py
                      draws them instead at the same ends (WIRE_ENDS) and pulls the caught one into a V. Lower LODs keep theirs.
  island KITTT.SH  -> textures _cvn64t.PIC / _cvn64td.PIC (damaged island), and the whole island moved (-15, 0, +1) units:
                      FA.EXE r15+ spawns the island of a cvnNN.NT at the Nimitz spot (F2 360, 0, -195); the stock Kitty
                      island spot is (300, 0, -190) F2 = 4 x SH units (sh_shift.py)
  wreck  KITT_A.SH -> texture _cvn64_a.PIC
usage: python3 cvn64_stock.py hull|island|wreck IN.SH OUT.SH   |   python3 cvn64_stock.py ends"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sh_shift import shift_file

# stock high-LOD wire ends (x, fwd in SH units; port end first), aft-most first = F2 boxes 0x12..0x15 (ship_wires --ends)
WIRE_ENDS = [(-46, -250, 58, -228), (-52, -222, 52, -200), (-59, -192, 45, -170), (-65, -161, 38, -139)]
WIRE_OPS = ((0x764, 14), (0x20ff, 177), (0x2105, 179), (0x210b, 181))   # CODE offset of `BC 9F 72 00 <slot*8>`, slot
CODE = 0x400
ISLAND_SHIFT = (-15, 0, 1)                           # (x, up, fwd) SH units = (Kitty spot - Nimitz spot) / 4
TEX = {'hull': {'_kitt.PIC': '_cvn64.PIC'}, 'island': {'_kittt.PIC': '_cvn64t.PIC', '_kitttd.PIC': '_cvn64td.PIC'},
       'wreck': {'_kitt_a.PIC': '_cvn64_a.PIC'}}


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
        for a, s in WIRE_OPS:
            assert d[CODE + a:CODE + a + 6] == b'\xbc\x9f\x72\x00' + (8 * s).to_bytes(2, 'little'), hex(a)
            d[CODE + a:CODE + a + 6] = b'\xbc\x9f' * 3
    if kind == 'island':
        d = bytearray(shift_file(bytes(d), ISLAND_SHIFT))
    retex(d, TEX[kind])
    open(dst, 'wb').write(d)
    print(dst, kind)


if __name__ == '__main__':
    if sys.argv[1] == 'ends':
        print(';'.join('%d,%d,%d,%d' % w for w in WIRE_ENDS))
    else:
        main(*sys.argv[1:4])
