"""FA.EXE carrier auto-taxi fix (Kuoyi 2026-12-07). Never touches the input file.
usage: python fa_autotaxi.py FA.EXE OUT.EXE

After an autopilot landing on a carrier (_CARRIERProc ship), the landing state machine
0x4BC270 (state byte 0x50CF63, dispatch table 0x4BD1A8 for states 0x13..0x1E) taxis the
aircraft to a parking spot. Spot n = the ship SH's F2 point 0x19+n (0x4BD510); the free
spot is taken by 0x4BD420 every frame (bl = spot found).
  state 0x1A  taxi straight to the spot, stop when within 0xC800 (trap landings, helicopters)
  state 0x1B  after a roll-out: taxi via 4 waypoints (+0x62/+0x74/+0x86/+0x98 of the ship
              entry, states 0x1B..0x1E), then 0x1A. The waypoints are never filled = ship origin.
Bugs fixed:
 1. No free spot: states 0x1A/0x1B pushed a "taxi" order into the aircraft every frame
    (0x4BCA7A / 0x4BCC9D) = endless slide off the deck (TICON helicopters). Now both jump
    to the "arrived at the spot" code 0x4BCAE0 (stop, hold, end autopilot).
 2. Spot count (entry +0xE0) was 9 for every ship (4 for ships set up after a clem.NT), even
    when the SH has fewer F2 points 0x19.. (missing point -> 0x42E100 returns 0 -> crash).
    Now 0x4BDB30 counts the ship's own points 0x19..0x22 (max 10; owner words +0x111..+0x124
    fit in the 0x134 entry) and the clem.NT "4" write is skipped.
 3. Roll-out landings skip the 4 origin waypoints: state 0x1B with a spot goes to 0x1A at once.
The CRC32 of the output is forged back to the input's CRC (4 spare bytes after .text).
"""
import sys, zlib, struct
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
off = lambda va: va - 0x401000 + 0x400

def put(va, old, new):
    o = off(va); old = bytes.fromhex(old) if isinstance(old, str) else old
    if d[o:o+len(new)] == new: sys.exit(f'{va:#x} already patched')
    assert d[o:o+len(old)] == old, (hex(va), d[o:o+len(old)].hex())
    assert len(new) <= len(old)
    d[o:o+len(new)] = new

jmp = lambda at, to: b'\xe9' + struct.pack('<i', to - (at + 5))
ARRIVE = 0x4BCAE0
# 1. no spot -> arrived (stop) instead of "taxi" every frame
put(0x4BCA7A, '6a0a6a106a08', b'\xeb' + bytes([ARRIVE - 0x4BCA7C]))       # state 0x1A
put(0x4BCC9D, '6a0a6a106a08', jmp(0x4BCC9D, ARRIVE))                      # state 0x1B
# 3. state 0x1B with a spot -> state 0x1A (taxi straight to the spot)
put(0x4BCCC4, '8b0db1d050008d54241c', b'\xb9\x1a\x00\x00\x00' + jmp(0x4BCCC9, 0x4BD14A))
# 2. spot count = number of F2 points 0x19.. on this ship's SH (max 10)
OLDBLK = ('6868ee4e00' 'ba02000000' '8b0d6dd25000' 'e8' + struct.pack('<i', 0x412030 - 0x4BDC92).hex() +
          '50' 'e8' + struct.pack('<i', 0x4D9660 - 0x4BDC98).hex() + '83c408' '85c0' '7509'
          '66c70578cb50000900')
code = bytearray(b'\x53\x31\xdb')                     # push ebx; xor ebx,ebx
L = 0x4BDC7D + len(code)
code += b'\x8d\x53\x19'                               # L: lea edx,[ebx+0x19]
code += b'\xb9' + struct.pack('<I', 0x50D268)          # mov ecx,0x50d268 (as 0x4BDB30 does)
code += jmp(0x4BDC7D + len(code), 0x42E100).replace(b'\xe9', b'\xe8', 1)   # call 0x42e100
code += b'\x85\xc0\x74\x06'                           # test eax,eax; je D
code += b'\x43\x83\xfb\x0a'                           # inc ebx; cmp ebx,10
code += b'\x7c' + bytes([(L - (0x4BDC7D + len(code) + 2)) & 0xff])          # jl L
code += b'\x66\x89\x1d' + struct.pack('<I', 0x50CB78)  # D: mov [entry+0xE0],bx
code += b'\x5b'                                       # pop ebx
code += b'\x90' * (len(bytes.fromhex(OLDBLK)) - len(code))
put(0x4BDC7D, OLDBLK, bytes(code))
put(0x4BDCE6, '7509', b'\xeb\x09')                    # skip the clem.NT "4 spots" write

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
print(f'{dst}: carrier auto-taxi fix, crc {crc0:#010x} kept')
