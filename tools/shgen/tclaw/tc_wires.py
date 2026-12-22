#!/usr/bin/env python3
"""TCLAW0.SH (tc_build) -> TCLAW.SH: CVN68-style drawn arresting wires (ship_wires) + the JBD (tc_jbd) in one block.
usage: python3 tc_wires.py IN.SH OUT.SH"""
import sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.join(_HERE, '..', 'ship_wires')]
import tc_geom as G
import tc_jbd
import ship_wires

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = open(sys.argv[1], 'rb').read()
    out, info = ship_wires.build(d, x0=G.WIRE_X[0], x1=G.WIRE_X[1], extra=tc_jbd.extra,
                                     hide=(int(G.DECK_HW), int(G.ZD), int(G.SB_ZT)))
    assert len(out) < 65536, len(out)
    open(sys.argv[2], 'wb').write(out)
    print(len(out), info)
