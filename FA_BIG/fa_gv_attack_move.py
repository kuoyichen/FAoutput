"""FA.EXE: ships and ground vehicles keep moving while they attack (Kuoyi 2026-12-09).
Never touches the input file.  usage: python fa_gv_attack_move.py FA.EXE OUT.EXE

_GVProc (0x473DB0, also used by _CARRIERProc) think handler 0x473F50, attack state 0x20
(0x474339):
  - every ship, and tanks vs aircraft/ships, went to 0x474455: command 0x11 "face the
    target, speed 0" for 15-30 s, re-issued each re-think = stopped for the whole attack.
  - tanks vs ground targets manoeuvre at NT speed, but 50% of the time with speed 0
    (xor di,di at 0x4743D1 / 0x4743DD).
Fix:
 1. 0x474455 -> jmp 0x47450C: follow the mission route (0x473DE0) at normal speed while
    attacking; with no route the unit gets the old idle/hold command. Weapons are aimed and
    fired by the targeting code (msg 5, 0x4736F0), which does not depend on this command.
 2. 0x4743D1 / 0x4743DD: keep di (NT speed) instead of 0 -> tanks never stop to shoot.
An NT AI program (NPC ctName .BI) still runs first and wins if it issues a move.
The CRC32 of the output is forged back to the input's CRC (4 spare bytes after .text).
"""
import sys, zlib, struct
src, dst = sys.argv[1], sys.argv[2]
assert src.lower() != dst.lower()
d = bytearray(open(src, 'rb').read()); crc0 = zlib.crc32(d)
off = lambda va: va - 0x401000 + 0x400

def put(va, old, new):
    o = off(va); old = bytes.fromhex(old)
    if d[o:o+len(new)] == new: sys.exit(f'{va:#x} already patched')
    assert d[o:o+len(old)] == old, (hex(va), d[o:o+len(old)].hex())
    assert len(new) == len(old)
    d[o:o+len(new)] = new

jmp = lambda at, to: b'\xe9' + struct.pack('<i', to - (at + 5))
put(0x474455, 'b90f000000', jmp(0x474455, 0x47450C))   # attack: follow route, don't stop
put(0x4743D1, '6633ff', b'\x90\x90\x90')                # tank manoeuvre: keep speed
put(0x4743DD, '6633ff', b'\x90\x90\x90')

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
print(f'{dst}: ships/vehicles keep moving while attacking, crc {crc0:#010x} kept')
