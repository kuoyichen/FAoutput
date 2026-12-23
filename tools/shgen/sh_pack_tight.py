#!/usr/bin/env python3
"""Pack an SH's sections tightly in the file (no FileAlignment padding) to win room for CODE.

FA.EXE's SH loader (0x41E990..0x41EEEC) finds each section by name and copies VirtualSize bytes from
PointerToRawData (it never looks at SizeOfRawData or FileAlignment), so the raw data of every section can start
right after the previous one (4-byte aligned).  Typical gain: .idata 0xe0 used of 0x200, CODE padding to 0x200,
.reloc padding -> 300-800 bytes, while the file stays < 65,536 bytes (FA reads the size as 16 bits).
VAs, CODE bytes, relocations and imports are unchanged.
Usage: python3 sh_pack_tight.py IN.SH OUT.SH
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections


def pack(d):
    d = bytes(d)
    pe, opt, secs = pe_sections(d)
    nsec = struct.unpack_from('<H', d, pe + 6)[0]
    soh = struct.unpack_from('<I', d, pe + 24 + 60)[0]
    rdir = pe + 24 + 96 + 8 * 5
    rel_rva, rel_sz = struct.unpack_from('<II', d, rdir)
    out = bytearray(d[:soh])
    for s in sorted(secs, key=lambda s: s['ro']):
        need = s['vs']
        if s['name'] == '.reloc':
            need = max(rel_rva - s['va'] + rel_sz, 8)
        need = min(need, s['rs']) if s['rs'] else need
        need = (need + 3) & ~3
        while len(out) % 4: out += b'\x00'
        ro = len(out)
        out += d[s['ro']:s['ro'] + need]
        struct.pack_into('<I', out, s['hdr'] + 20, ro)       # PointerToRawData
        struct.pack_into('<I', out, s['hdr'] + 16, need)     # SizeOfRawData = bytes really stored
        if s['name'] == '.reloc' and s['vs'] > need:
            struct.pack_into('<I', out, s['hdr'] + 8, need)  # VirtualSize too: the loader copies VirtualSize bytes from the file
    return bytes(out)


if __name__ == '__main__':
    d = open(sys.argv[1], 'rb').read()
    o = pack(d)
    open(sys.argv[2], 'wb').write(o)
    print(sys.argv[1], len(d), '->', len(o))
