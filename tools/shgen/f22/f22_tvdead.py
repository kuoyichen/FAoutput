#!/usr/bin/env python3
"""Patch the auto-TV stick target of an existing F22/ATF SH in place (Kuoyi 2026-12-23: dead zone, TV only past
half stick).  Replaces the 38-byte threshold/clamp block after `mov esi, [0x5451ec]` with a dead-zone remap:
target = sign x min(|stick| - DEAD, 256 - DEAD) x 256/(256 - DEAD) (padded with nop); no relocs there.  Usage: f22_tvdead.py IN.SH OUT.SH [DEAD=128]"""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import keystone, f22_cs
OLD = bytes.fromhex('83fe407d0783fec07e0231f681fe000100007e05be0001000081fe00ffffff7d05be00ffffff')


def patch(d, dead=128):
    d = bytearray(d)
    k = d.find(bytes.fromhex('8b35ec515400') + OLD); assert k > 0 and d.find(OLD, k + 7) < 0, 'TV block not found'
    k += 6
    span = 256 - dead; sh = span.bit_length() - 1; assert 1 << sh == span
    src = f"""
        mov edx, esi
        sar edx, 31
        xor esi, edx
        sub esi, edx
        sub esi, {dead}
        jg t1
        xor esi, esi
    t1:
        cmp esi, {span}
        jle t2
        mov esi, {span}
    t2:
        shl esi, {8 - sh}
        xor esi, edx
        sub esi, edx"""
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    new = bytes(ks.asm(src, 0)[0])
    assert len(new) <= len(OLD), len(new)
    pe, opt, secs = f22_cs.pe_sections(d); cs = next(s for s in secs if s['name'] == 'CODE')
    R = f22_cs.relocs_of(d); o = k - cs['ro']
    assert not any(o - 3 <= r < o + len(OLD) for r in R), 'reloc inside'
    d[k:k + len(OLD)] = new + b'\x90' * (len(OLD) - len(new))
    return bytes(d)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]; dead = int(sys.argv[3]) if len(sys.argv) > 3 else 128
    open(dst, 'wb').write(patch(open(src, 'rb').read(), dead)); print('wrote', dst)
