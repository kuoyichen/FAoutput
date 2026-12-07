"""FA.EXE VTOL nozzle animation fix (per-aircraft _PLvtAngle). Never touches the input file.
usage: python fa_vtol_fix.py FA.EXE OUT.EXE

Bug (found 2026-12-07, F-35B with several aircraft in the mission):
  Before each object is drawn, 0x4AB450 clears the SH draw variables and refills them from the
  object being drawn (edi): gear, flaps, AB, ... But the vectoring angle _PLvtAngle (word 0x580BA0)
  is filled at 0x4AB68D from [0x50D076] = the PHYSICS working copy (0x50CE80 + 0x1F6), i.e. the
  aircraft that was simulated last, not the one being drawn. With one aircraft that is the player,
  so it works; with several, every VTOL SH (nozzles, lift-fan doors, ...) gets some other aircraft's
  angle (usually an AI's 0).
Fix: 8B 0D 76 D0 50 00  mov ecx,[0x50D076]  ->  8B 8F F6 01 00 00  mov ecx,[edi+0x1F6]
  (same length; FA already reads [edi+0x1F6] a few lines above at 0x4AB658).
The CRC32 of the output is forged back to the input's CRC (4 spare bytes after .text), like crc_match.py,
so launchers that check the CRC (FAex) still accept it. Works on stock FA.EXE and on FA_BIG builds.
"""
import sys, zlib
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
o = 0x4AB68D - 0x401000 + 0x400
OLD, NEW = bytes.fromhex('8b0d76d05000'), bytes.fromhex('8b8ff6010000')
if d[o:o+6] == NEW: sys.exit('already patched')
assert d[o:o+6] == OLD, d[o:o+6].hex()
d[o:o+6] = NEW
pos = 0x400 + 0xe7b6c + 0x10
d[pos:pos+4] = b'\0\0\0\0'
base = zlib.crc32(d); cols = []
for i in range(32):
    e = bytearray(d); e[pos+i//8] ^= 1 << (i % 8); cols.append(zlib.crc32(e) ^ base)
basis = {}
for i in range(32):
    v, m = cols[i], 1 << i
    for b in range(31, -1, -1):
        if not (v >> b) & 1: continue
        if b in basis: v ^= basis[b][0]; m ^= basis[b][1]
        else: basis[b] = (v, m); break
v, m = base ^ crc0, 0
for b in range(31, -1, -1):
    if (v >> b) & 1: v ^= basis[b][0]; m ^= basis[b][1]
assert v == 0
for i in range(32):
    if (m >> i) & 1: d[pos+i//8] ^= 1 << (i % 8)
assert zlib.crc32(d) == crc0
open(dst, 'wb').write(d)
print(f'{dst}: _PLvtAngle read from the drawn object, crc {crc0:#010x} kept')
