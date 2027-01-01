#!/usr/bin/env python3
"""store_kind_fix.py IN.SH OUT.SH   (Kuoyi 2026-12-14: FAB-250/500 bombs drawn as rocket pods)
Patches every ww2auto store-slot x86 block of a built SH in place (same length, no reloc change): the old code drew a
JT store as a BOMB only when its short name started 'MK-8' and as a rocket POD otherwise; the new code (= ww2auto.py
store_x86) draws a BOMB unless the name is a rocket pod ('LAU-', 'S-') or a torpedo ('Mk-1')."""
import sys, re
OLD = bytes.fromhex('c607038b420585c0742081384d4b2d387505c60702eb1381384d6b2d31740881384d6b2d347503c60704619d')
NEW = bytes.fromhex('c607028b420585c0742081384c41552d7414668138532d740d81384d6b2d317509c60704eb04c6070390619d')
# v1 builds (before the torpedo kind, PR #618): 'MK-8' -> bomb else pod, 28-byte tail from the class-7 test.  The
# patch drops the name-pointer null test (a class-7 JT always has its short name) to fit:
#   cmp [edx],7; jne fin; mov [edi],BOMB; mov ecx,[edx+5]; '-' at [ecx+1] (S-5/S-8) or 'L' at [ecx] (LAU) -> POD
OLD1 = re.compile(re.escape(bytes.fromhex('803a0775')) + b'.' + re.escape(bytes.fromhex('c607038b420585c0740b81384d4b2d387503c60702619d')), re.S)
NEW1 = bytes.fromhex('803a077515c607028b4a058079012d740580394c7504fe079090619d')
assert len(OLD) == len(NEW) and len(NEW1) == 28
src, dst = sys.argv[1:3]
b = open(src, 'rb').read(); n = b.count(OLD); m = b.count(NEW) + b.count(NEW1)
b = b.replace(OLD, NEW); b, n1 = OLD1.subn(NEW1, b)
open(dst, 'wb').write(b)
print('%s: %d store blocks patched (%d torpedo-era, %d v1)%s' % (dst, n + n1, n, n1, ' (%d already new)' % m if m else ''))
