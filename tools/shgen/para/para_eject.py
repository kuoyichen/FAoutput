#!/usr/bin/env python3
"""PARA.SH = FA factory EJECT.SH (ejected pilot) locked to its parachute pose.

EJECT.SH picks its pose from _PLstate (0x22 seat+rocket, 0x23 free fall, 0x24/0x25 chute)
and _PLdead. As a JT shape those are the PLAYER's values, so it would show the seat.
This flips the conditional jumps after every `cmp word [_PLstate], imm` / `cmp word [_PLdead], 0`
as if _PLstate == 0x25 (chute open) and _PLdead == 0. Only 20 bytes change; textures are
the factory _EJECTC.PIC.  usage: para_eject.py SH/EJECT.SH SH/PARA.SH
"""
import sys
src, dst = sys.argv[1:3]
d = bytearray(open(src, 'rb').read())
B, N = 1024, 14600                     # EJECT.SH CODE raw offset / size
VARS = {b'\xf6\x48\x00\x00': 0x25,     # _PLstate thunk slot -> chute open
        b'\xf0\x48\x00\x00': 0}        # _PLdead  thunk slot -> alive
n = 0
i = B
while True:
    i = d.find(b'\x66\x83\x3d', i, B + N)
    if i < 0:
        break
    a, imm, op = bytes(d[i+3:i+7]), d[i+7], d[i+8]
    if a in VARS and op in (0x74, 0x75):
        eq = imm == VARS[a]
        taken = (op == 0x75) != eq
        d[i+8:i+10] = bytes([0xEB, d[i+9]]) if taken else b'\x90\x90'
        n += 1
    i += 1
assert n == 10, n
open(dst, 'wb').write(d)
print(dst, 'patched', n, 'branches')
