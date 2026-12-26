#!/usr/bin/env python3
"""A-7 (from the A-6A a6a_lodsel.py): parked aircraft always use the main LOD (only it folds), like
e2c_fold.lod_selector, run after a7_fold.py, fold_static.py and a7_ctl.py.  The header LOD switches (C8 at 0x59 / 0x61, A6 at 0x69) jump to entry stubs in a new block
that keep their low-detail target unless the drawn aircraft is parked (the a6a_fold test: gear down, |speed| < 1
ft/s, height over the surface <= AGL_MAX, afterburner off), then go to the main LOD (0x6f).
Usage: a6a_lodsel.py IN.SH OUT.SH"""
import os, sys, struct
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_stores import find_thunk
import a7_fold as W
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
LOD_OPS = (0x59, 0x61, 0x69)
LOD0 = 0x6f
ENTRY_AT = 0x3c08        # dead bytes of the stock right main-gear part 0x3bf5 (a7_gear.py put an 18-byte F0 trampoline
                         # at its start; its old faces up to the 1E at 0x3d67 are never run): the entry stubs must be
                         # within rel16 reach of the header, the common x86 goes to the new block
OLD_PART, OLD_END = 0x3bf5, 0x3d67


def build(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    CB = code['va']; nxt = min(s['va'] for s in secs if s['va'] > CB)
    tail = bytes(c).find(SIG)
    assert c[LOD0] == 0xE2, 'main LOD does not start with the texture op'
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    tg = {}
    for p in LOD_OPS:
        if c[p] == 0xC8: tg[p] = p + 8 + h16(p + 6)
        else: assert c[p] == 0xA6, hex(p); tg[p] = p + 6 + h16(p + 2)
    targets = sorted(set(tg.values()))
    assert c[OLD_PART:OLD_PART + 3] == b'\xf0\x00\xe8' and c[OLD_PART + 17] == 0xC3 and c[OLD_END] == 0x1E
    assert ENTRY_AT + 12 * len(targets) <= OLD_END, 'no dead bytes for the entries'
    E0 = ENTRY_AT
    def src(thunk):
        s = ['pushfd', 'pushad',
             'mov ecx, dword ptr [0x51ce26]', 'test ecx, ecx', 'jle out',
             'movzx edx, word ptr [0x580bec]', 'cmp cx, dx', 'jne out',
             'mov esi, dword ptr [edx*4 + 0x553848]', 'test esi, esi', 'je out',
             'cmp byte ptr [esi], 4', 'jne out',
             'test byte ptr [esi + 0x16f], 0x40', 'jz out',
             'test byte ptr [esi + 0x16f], 0x20', 'jnz out',
             'mov edx, dword ptr [esi + 0x34]', 'add edx, 0xff', 'cmp edx, 0x1fe', 'ja out',
             'mov edx, dword ptr [esi + 0x15]', 'sub edx, dword ptr [esi + 0x2f]', f'cmp edx, {W.AGL_MAX}', 'jg out',
             f'mov dword ptr [esp + 36], {CB + LOD0:#x}',
             'out:', 'popad', 'popfd', f'push {thunk:#x}', 'ret']
        return '\n'.join(s)
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    probe = bytes(ks.asm(src(0x12345678), CB + tail)[0])
    L = (len(probe) + 1) & ~1
    if L > nxt - CB - len(c): return None
    thunk = CB + find_thunk(c, tail) + L
    b = bytes(ks.asm(src(thunk), CB + tail)[0]); assert len(b) == len(probe)
    rel = [b.find(struct.pack('<I', v)) for v in (CB + LOD0, thunk)]
    assert min(rel) > 0
    ext = []
    for k, t in enumerate(targets):                  # entry: F0 00, push target VA, jmp rel32 -> common (block)
        e = E0 + 12 * k
        c[e:e + 12] = b'\xf0\x00\x68' + struct.pack('<I', CB + t) + b'\xe9' + struct.pack('<i', tail - (e + 12))
        ext.append(e + 3)
    for p in LOD_OPS:
        e = E0 + 12 * targets.index(tg[p])
        if c[p] == 0xC8: struct.pack_into('<h', c, p + 6, e - (p + 8))
        else: struct.pack_into('<h', c, p + 2, e - (p + 6))
    print(f'LOD selector: entries at {E0:#x}, {len(b)} B x86 at {tail:#x}: parked -> main LOD, targets', [hex(t) for t in targets])
    return insert_blocks(d, pe, secs, code, c, tail, b + bytes(L - len(b)), rel, extra_abs=ext)


def main():
    d = open(sys.argv[1], 'rb').read()
    out = build(d)
    if out is None: out = build(bytes(grow_vas(d, 0x1000)))
    assert len(out) < 65536, len(out)
    open(sys.argv[2], 'wb').write(out)
    print(sys.argv[2], len(out), 'B')


if __name__ == '__main__':
    main()
