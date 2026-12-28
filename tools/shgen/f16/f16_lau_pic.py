#!/usr/bin/env python3
"""F16_28: paint the LAU rocket-pod front (19 tube mouths, a4_pic.lau) into the free block f16_stores.LAU_UV of _F16.PIC.
usage: f16_lau_pic.py IN.PIC OUT.PIC"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'a4'))
import a4_pic
a4_pic.LAU_UV = (144, 188, 175, 219)
b = bytearray(open(sys.argv[1], 'rb').read())
fmt, w, h, po, ps = struct.unpack('<HIIII', b[:18]); ro, rs = struct.unpack('<II', b[0x22:0x2a])
offs = struct.unpack('<%dI' % h, b[ro:ro + rs]) if rs == 4 * h else [po + i * w for i in range(h)]
out, n = a4_pic.lau(b, offs, h, 0)
open(sys.argv[2], 'wb').write(out); print(sys.argv[2], n, 'texels')
