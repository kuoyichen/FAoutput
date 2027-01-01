#!/usr/bin/env python3
"""Crash fix found 2026-12-26 by fa_render on Kuoyi's edited A6.SH (A6_2): the untextured zero-area windscreen-base line
face 0x1460 [(-3,44,8) (0,44,8) (3,44,8)] (stock has it at up 10, where it did not trip) makes FA's flat filler run off
the screen from behind / above (az 0, el 10..35, 120 ft) and the frame crashes - the same thing as the A-7 windscreen
line (tools/shgen/a7/a7_linefix.py).  The line draws nothing, so it is skipped (`38 rel16` over its first 3 bytes).
Usage: python3 a6_linefix.py IN.SH OUT.SH"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'a7'))
import a7_linefix
a7_linefix.FACES = (0x1460,)

if __name__ == '__main__':
    open(sys.argv[2], 'wb').write(a7_linefix.fix(open(sys.argv[1], 'rb').read()))
    print('wrote', sys.argv[2])
