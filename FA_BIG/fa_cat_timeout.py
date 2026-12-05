"""FA.EXE catapult time-out patch. Never touches the input file.
usage: python fa_cat_timeout.py FA.EXE OUT.EXE [seconds]   (stock 4, default 1)

How FA flies the player off the carrier (found 2026-12-05, see skill/FA_catapult.MD):
  take-off script 0x4BADB0, state 9 (catapult) handler 0x4BBADF queues two autopilot commands
  cmd 1: hold the carrier heading, wings level, until speed >= Vs + 100 fps (0x4BBB17)
         OR a timer runs out (push 4 at 0x4BBB54 = 4 seconds)
  cmd 2: level flight for 3 s (push 3 at 0x4BBB6E), then 0x4BC1A0 gives the stick back
  Vs = 1G envelope min speed at the current altitude (PT envelope speeds are fps).
  During the stroke 0x49F840 adds 150 ft/s^2 and caps speed at 293 fps (static carrier data),
  so any aircraft with Vs > 193 fps never meets the speed test and always runs the full timer.
Only the timer byte changes; jets that end the stroke on speed (stock F/A-18 ~1.1 s) are unaffected.
The CRC32 of the output is forged back to the input's CRC (4 spare bytes after .text), like crc_match.py.
"""
import sys, zlib
src, dst = sys.argv[1], sys.argv[2]
sec = int(sys.argv[3]) if len(sys.argv) > 3 else 1
assert src.lower() != dst.lower() and 1 <= sec <= 127
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
o = 0x4BBB54 - 0x401000 + 0x400
assert d[o] == 0x6A, d[o:o+2].hex()            # push imm8
print(f'timer {d[o+1]} s -> {sec} s')
d[o+1] = sec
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
print(f'{dst}: catapult timer {sec} s, crc {crc0:#010x} kept')
