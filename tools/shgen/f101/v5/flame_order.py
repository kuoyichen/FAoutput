#!/usr/bin/env python3
"""F101A_5: afterburner flame draw order (Kuoyi 22:28 "後燃器焰跟機身有穿透遮蔽問題").
The v3 flame was drawn at the old BUC flame spot in the BSP (F0 0xF39 -> 12 00 -> trampoline at 0x2BEE), so body faces drawn
later (boom, rear fuselage) painted over the near flame.  FA has no z-buffer: now each engine's flame is its own leaf hung
on the main BSP root (sh_edit_note sec. 10 method 1/2): node R (eye right of / behind the right flame) -> rest first, then
the right flame, else the flame first and the body over it; node L likewise; last = copy of the original root.
Leaves are F0 x86: grow-over-3s code (same as sh_ab_flame --grow), then draw only if _PLafterBurner == 1.
The flame faces (3-frame op-40 groups) are copied from the existing flame block; the old call site just returns.
usage: flame_order.py IN.SH OUT.SH [--nogrow]   (--nogrow = preview build, flame full length at once)"""
import os, sys, struct
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(H0, '../..'), '/home/user/FAoutput/tools/shgen']
from sh_subdivide import pe_sections, insert_blocks, main_lod
import keystone
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
F0, OLD = 0xF39, 0x2BEE
NOZ, TAIL, GROW = -36, -84, 3000
# plane tests, (x, up, fwd); sum n*(eye+d) >= 0 -> A (rest) first, then B (flame) = flame drawn last
PLANE = {'R': ((11585, 0, -11585), (-8, 0, 36)),     # eye x - 8 >= eye fwd + 36: right side behind the nozzle line, or behind
         'L': ((-11585, 0, -11585), (8, 0, 36))}
ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
def grow_src(TBL, tails, here):
    st = "\n".join(f"mov word ptr [ebx + {tp - here}], ax" for tp in tails)
    return f"""
        pushfd
        pushad
        call next
    next:
        pop ebx
        movzx ecx, word ptr [0x580bec]
        mov edi, ecx
        and edi, 31
        shl edi, 4
        lea edi, [ebx + edi + {TBL - here}]
        call dword ptr [0x593758]
        cmp word ptr [edi], cx
        jne restart
        mov edx, eax
        sub edx, dword ptr [edi + 8]
        cmp edx, 1000
        jbe keep
    restart:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
    keep:
        mov dword ptr [edi + 8], eax
        sub eax, dword ptr [edi + 4]
        cmp eax, {GROW}
        jbe ok
        mov eax, {GROW}
    ok:
        imul eax, eax, 850
        add eax, {150 * GROW}
        imul eax, eax, {NOZ - TAIL}
        xor edx, edx
        mov ecx, {1000 * GROW}
        div ecx
        neg eax
        add eax, {NOZ}
        {st}
        popad
        popfd"""
def main():
    global NOGROW
    src, dst = sys.argv[1:3]; NOGROW = '--nogrow' in sys.argv
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0xC00:                       # ~2.4 KB needed
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    VA0 = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']]); tail = bytes(c).find(SIG)
    # existing pieces
    assert c[F0:F0 + 2] == b'\xf0\x00' and c[F0 + 2:F0 + 5] == b'\x66\x83\x3d' and c[F0 + 17] == 0x68
    AB = struct.unpack_from('<I', c, F0 + 5)[0]; THUNK = struct.unpack_from('<I', c, F0 + 18)[0]
    assert c[OLD:OLD + 2] == b'\xf0\x00'
    j = bytes(c).find(b'\x61\x9d\x68', OLD, OLD + 300); FB = struct.unpack_from('<I', c, j + 3)[0] - VA0
    assert c[FB] == 0x82 and struct.unpack_from('<H', c, FB + 2)[0] == 16
    vb = bytes(c[FB:FB + 6 + 96]); V = [struct.unpack_from('<3h', vb, 6 + 6 * i) for i in range(16)]
    groups = []; p = FB + 102
    for _ in range(8):
        assert c[p:p + 4] == b'\x40\x00\x03\x00'
        s0 = p + 4 + struct.unpack_from('<h', c, p + 4)[0]          # first branch start
        q = bytes(c).find(b'\x48\x00', s0); end = q + 4 + struct.unpack_from('<h', c, q + 2)[0]
        groups.append(bytes(c[p:end])); p = end
    assert c[p] == 0x1E
    L0, n0, _, e = main_lod(c)[0]; ROOT = e
    while c[ROOT] == 0xF6: ROOT += 7
    assert c[ROOT] == 0x06 and c[ROOT + 1] == 0 and c[ROOT + 18] == 0x38
    TA = ROOT + 16 + struct.unpack_from('<h', c, ROOT + 14)[0]; TB = ROOT + 18 + struct.unpack_from('<h', c, ROOT + 16)[0]
    tail_y = [i for i, v in enumerate(V) if v[1] in (TAIL,)]
    assert len(tail_y) == 8, V
    def build(L):
        blk = bytearray(); at = {}; relocs = []
        for k, gs in (('segR', groups[:4]), ('segL', groups[4:])):
            at[k] = tail + len(blk); blk += vb + b''.join(gs) + b'\x1e'
        while len(blk) % 4: blk += b'\x00'
        at['TBL'] = tail + len(blk); blk += bytes(32 * 16)
        tails = [at[k] + 6 + 6 * i + 2 for k in ('segR', 'segL') for i in tail_y]
        for side in 'RL':
            o = tail + len(blk); at['leaf' + side] = o
            here = o + 2 + 2 + 5                                     # address of `next:` (f0 00, pushfd, pushad, call)
            g = bytes(ks.asm(grow_src(at['TBL'], tails, here), 0)[0]); assert g[2] == 0xE8
            if NOGROW: g = b''                                       # preview build: full length at once
            endo = None
            def tail_x86(endva):
                return bytes(ks.asm(f"""
                    cmp word ptr [{AB + L}], 1
                    jne skip
                    push {VA0 + at['seg' + side]}
                    push {THUNK + L}
                    ret
                skip:
                    push {endva}
                    push {THUNK + L}
                    ret""", 0)[0])
            t0 = tail_x86(0x11111111)
            endo = o + 2 + len(g) + len(t0)
            t = tail_x86(VA0 + endo); assert len(t) == len(t0)
            body = b'\xf0\x00' + g + t + b'\x1e'
            for val in (AB + L, VA0 + at['seg' + side], THUNK + L, VA0 + endo):
                k = 0
                while True:
                    k = body.find(struct.pack('<I', val), k)
                    if k < 0: break
                    relocs.append(o + k - tail); k += 4
            blk += body
        names = ['N1', 'N2', 'BODY']
        for k in names: at[k] = tail + len(blk); blk += bytes(20)
        def node(k, nrm, dd, a, b):
            o = at[k]
            return struct.pack('<BB6h', 0x06, 0, nrm[0], dd[0], nrm[1], dd[1], nrm[2], dd[2]) + struct.pack('<hh', a - (o + 16), b - (o + 18)) + b'\x00\x00'
        nb = node('N1', *PLANE['R'], at['N2'], at['leafR']) + node('N2', *PLANE['L'], at['BODY'], at['leafL'])
        o = at['BODY']; nb += bytes(c[ROOT:ROOT + 14]) + struct.pack('<hh', TA - (o + 16), TB - (o + 18)) + b'\x00\x00'
        blk[at['N1'] - tail:] = nb
        return blk, at, sorted(set(relocs))
    blk, at, relocs = build(0); L = len(blk); blk, at, relocs = build(L); assert len(blk) == L
    room = nxt - VA0 - len(c); assert L <= room, (L, room)
    patch = b'\x12\x00' + struct.pack('<h', at['N1'] - (ROOT + 4)) + b'\x38' + struct.pack('<h', ROOT + 18 - (ROOT + 7))
    c[ROOT:ROOT + 18] = patch + b'\x1e' * (18 - len(patch))
    c[OLD] = 0x1E                                                   # old flame call site: return at once
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=tuple(relocs))
    assert len(out) < 65536
    open(dst, 'wb').write(out); print(f'{dst}: flame order block {L} B (room {room}), {len(relocs)} relocs, file {len(out)} B')
if __name__ == '__main__': main()
