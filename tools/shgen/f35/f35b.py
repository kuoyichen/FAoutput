#!/usr/bin/env python3
"""F35B (STOVL version) from the final F35A build (Kuoyi 2026-12-06: "based on the latest F35A.SH, start F35B.SH:
it takes off and lands vertically; a big door behind the cockpit opening to 45 deg with a turning lift fan inside,
a small door behind it and a door under the fan (both like the bay doors); the engine nozzle turns in three rings
and can point straight at the ground").

Stage 1: the three-bearing swivel nozzle (f35_noz.py) driven by _PLvtAngle; texture = its own copy of the A's PIC.

Usage: f35b.py SH/F35A.SH p.PIC OUT.SH OUT.PIC
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f35a


def setup():
    f35a.NOZ = True
    f35a.LIFT = True                # F35B_2: lift-fan door / fan / aux doors, belly doors under the fan
    import f35_bay_ab
    f35_bay_ab.BELLY = True
    import f35_ctl
    f35_ctl.STATIC0 = True          # F35B_5: neutral ailerons / stabs drawn statically (no C4 1-unit gap)
    f35a.TEXNAME = b'_f35b.PIC'


if __name__ == '__main__':
    import hashlib
    setup()
    pb = bytearray(open(sys.argv[2], 'rb').read())
    out = f35a.build(open(sys.argv[1], 'rb').read(), pic=pb)
    open(sys.argv[3], 'wb').write(out); open(sys.argv[4], 'wb').write(pb)
    print(hashlib.md5(out).hexdigest(), len(out))
