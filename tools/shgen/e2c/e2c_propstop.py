#!/usr/bin/env python3
"""E-2C / E-2D: AI aircraft parked with engines at idle kept spinning their props (Kuoyi 2026-12-22).

The props block (rotor_stop profile, CODE 0x8fa2..0x8fc5 in E2C_8 / E2D_5) stopped the blades only when
thrust obj+0x1EE < 3 %; the AI idles above that.  The WWII planes (ww2auto) use: run if thrust >= 20 %,
else stop when nearly stationary (|obj+0x34| small), else run (windmilling).  This rewrites the 35-byte
decision in place with that rule (HP 0 still stops).  edx = 1 run / 0 stop, as before.

Usage: e2c_propstop.py IN.SH OUT.SH
"""
import sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

AT, END = 0x8fa2, 0x8fc5
OLD = bytes.fromhex('31d28b46152b462f3d002400007f1366837e0e00740d81beee010000000300007c0142')
THR = 20                                       # % thrust (ww2auto POWER_THR)
SRC = f"""
    xor edx, edx
    cmp word ptr [esi + 0xe], 0
    je stop
    inc edx
    cmp byte ptr [esi + 0x1ef], {THR}
    jae run
    mov eax, dword ptr [esi + 0x34]
    add eax, 0x7f
    shr eax, 8
    jnz run
    dec edx
stop:
run:
"""


def main(src, dst):
    b = bytearray(open(src, 'rb').read())
    assert bytes(b[AT:END]) == OLD, 'props decision not found (expects E2C_8 / E2D_5)'
    code, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm(SRC, AT)
    code = bytes(code)
    assert len(code) <= END - AT, len(code)
    b[AT:END] = code + b'\x90' * (END - AT - len(code))
    open(dst, 'wb').write(b)
    print(dst, len(code), 'bytes +', END - AT - len(code), 'nop')


if __name__ == '__main__':
    main(*sys.argv[1:3])
