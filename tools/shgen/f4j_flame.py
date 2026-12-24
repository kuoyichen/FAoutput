#!/usr/bin/env python3
"""F-4J animated afterburner flame (Kuoyi 2026-12-24, same kind as F14/F18/F15: sh_ab_flame.py).

The stock F4J has one flame block per engine, each called by its own _PLafterBurner gadget (R F0 0x1637 ->
block 0x42fe, L F0 0x2064 -> block 0x4485; LOD1 0x5964 is left alone). A block = 82 (12 verts) + 8 FC: a cross
(vertical plane x = +-6, horizontal plane up -3, x +-4 / up -8..1 around the nozzle centre) in two segments,
nozzle fwd -56 -> tail -97.  sh_ab_flame.py only knows the 16-vert / 8-face single block (F14/F18/F15), so this
does the same per engine:
  * new block before the signature: 82 (8 verts: the same cross, one segment nozzle -56 -> TAIL), 4 faces
    (vertical / horizontal, both sides) each wrapped in `40 00 03 00` = 3 animated frames
  * the 3 frames from ab_flame_tex.frame() written into 3 free 41x61 areas of _F4J.PIC (0xFF, no face uses them)
  * the old block start becomes an F0 trampoline: grow x86 (flame 15% -> full in GROW ms after lighting, per
    aircraft by timeGetTime) + push block VA + push do_start_interp + ret (2 relocs)
Usage: python3 f4j_flame.py IN.SH IN.PIC OUT.SH OUT.PIC [--grow 3000] [--tail -112]
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections, insert_blocks
from sh_ab_flame import read_pic, put, SIG
from ab_flame_tex import frame

ENGINES = [dict(F0=0x1637, CALL=0x164E, OLD=0x42FE, CX=6), dict(F0=0x2064, CALL=0x207B, OLD=0x4485, CX=-6)]
NOZ, OTAIL = -56, -97
TAIL = -112                       # stock 41 long -> 56 (F15 62, F14 60)
SLOTS = [(187, 486, False), (187, 547, False), (119, 181, True)]   # free 0xFF areas of _F4J.PIC (u0, v0, rotated)


def uv(slot, t, s):               # t: 0 tail .. 1 nozzle; s: 0/1 across
    fu, fv, rot = SLOTS[slot]
    return (fu + 60 * t, fv + 40 * s) if rot else (fu + 40 * s, fv + 60 * t)


def grow_x86(Lpos, TBL, tails, GROW, LEN):
    """sh_ab_flame's grow code: ebx = Lpos after `call next; pop ebx`; TBL / tails are CODE offsets."""
    st = "\n".join(f"mov word ptr [ebx + {tp - Lpos}], ax" for tp in tails)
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
        lea edi, [ebx + edi + {TBL - Lpos}]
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
        imul eax, eax, {LEN}
        xor edx, edx
        mov ecx, {1000 * GROW}
        div ecx
        neg eax
        add eax, {NOZ}
        {st}
        popad
        popfd
    """


def main():
    src, psrc, dst, pdst = sys.argv[1:5]
    a = sys.argv[5:]
    GROW = int(a[a.index('--grow') + 1]) if '--grow' in a else 3000
    tailv = int(a[a.index('--tail') + 1]) if '--tail' in a else TAIL
    pb = bytearray(open(psrc, 'rb').read()); P = read_pic(pb)
    for k, (fu, fv, rot) in enumerate(SLOTS):
        F = frame(k)
        for r in range(61):
            for q in range(41):
                if rot: put(pb, P, fu + r, fv + q, F[r][q])
                else: put(pb, P, fu + q, fv + r, F[r][q])

    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 4000:
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG)
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    blk = bytearray(); tramps = []
    for E in ENGINES:
        F0, CALL, OLD, CX = E['F0'], E['CALL'], E['OLD'], E['CX']
        assert c[CALL:CALL + 2] == b'\x12\x00' and CALL + 4 + struct.unpack_from('<h', c, CALL + 2)[0] == OLD
        assert c[F0:F0 + 2] == b'\xf0\x00' and c[F0 + 17] == 0x68 and c[F0 + 22] == 0xC3
        thunk = struct.unpack_from('<I', c, F0 + 18)[0]
        n, t = struct.unpack_from('<HH', c, OLD + 2); assert c[OLD] == 0x82 and n == 12
        V0 = [struct.unpack_from('<3h', c, OLD + 6 + 6 * i) for i in range(n)]
        assert {v[1] for v in V0} == {NOZ, -75, OTAIL} and all(v[0] in (CX - 4, CX, CX + 4) for v in V0)
        hd = []                                       # stock headers: -x, +x, -up, +up (first segment)
        p = OLD + 6 + 6 * n
        for k in range(4):
            assert c[p] == 0xFC and c[p + 14] == 4; hd.append(bytearray(c[p:p + 14])); p += 39
        V = [(CX, NOZ, 1), (CX, NOZ, -8), (CX, tailv, 1), (CX, tailv, -8),
             (CX - 4, NOZ, -3), (CX + 4, NOZ, -3), (CX - 4, tailv, -3), (CX + 4, tailv, -3)]
        faces = [(hd[0], [2, 3, 1, 0]), (hd[1], [0, 1, 3, 2]), (hd[2], [6, 7, 5, 4]), (hd[3], [4, 5, 7, 6])]
        for h, _ in faces: struct.pack_into('<3b', h, 11, CX, -3, (NOZ + tailv) // 2)
        b0 = tail + len(blk)
        blk += struct.pack('<BBHH', 0x82, 0, 8, t) + b''.join(struct.pack('<3h', *v) for v in V)

        def fbytes(h, idx, slot):
            out = bytearray(h) + b'\x04' + struct.pack('<4H', *(t // 8 + i for i in idx))
            vert = len({V[i][0] for i in idx}) == 1
            ax = 2 if vert else 0
            lo = min(V[i][ax] for i in idx); hi = max(V[i][ax] for i in idx)
            for i in idx:
                out += struct.pack('<HH', *(round(x) for x in uv(slot, 1 if V[i][1] == NOZ else 0, (V[i][ax] - lo) / (hi - lo))))
            return out
        for h, idx in faces:
            at = tail + len(blk)
            fb = [fbytes(h, idx, k) for k in range(3)]
            L = [len(fb[0]) + 4, len(fb[1]) + 4, len(fb[2])]
            start = [at + 10, at + 10 + L[0], at + 10 + L[0] + L[1]]
            nn = at + 10 + sum(L)
            node = bytearray(b'\x40\x00\x03\x00')
            for k in range(3): node += struct.pack('<h', start[k] - (at + 4 + 2 * k))
            blk += node
            for k in range(3):
                blk += fb[k]
                if k < 2:
                    j = tail + len(blk); blk += b'\x48\x00' + struct.pack('<h', nn - (j + 4))
            assert tail + len(blk) == nn
        blk += b'\x1e'
        while len(blk) % 4: blk += b'\x00'
        TBL = tail + len(blk); blk += bytes(32 * 16)
        tails = [b0 + 6 + 6 * i + 2 for i, v in enumerate(V) if v[1] == tailv]
        Lpos = OLD + 2 + 2 + 5
        body = bytes(ks.asm(grow_x86(Lpos, TBL, tails, GROW, NOZ - tailv), 0)[0]); assert body[2] == 0xE8
        if GROW == 0: body = b''                      # full length at once (preview)
        tramps.append((OLD, body, b0, thunk))
    L = len(blk)
    room = nxt - code['va'] - len(c)
    if L > room: sys.exit(f'no room: need {L}, have {room}')
    rel = []
    for OLD, body, b0, thunk in tramps:
        pp = OLD + 2 + len(body)
        c[OLD:pp + 11] = b'\xf0\x00' + body + b'\x68' + struct.pack('<I', code['va'] + b0) + b'\x68' + struct.pack('<I', thunk + L) + b'\xc3'
        assert pp + 11 <= OLD + 6 + 72 + 8 * 39
        rel += [pp + 1 - tail, pp + 6 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=tuple(rel))
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print(f'{dst}: 2 flame blocks {L} B at CODE+{tail:#x}, length {NOZ - tailv}, grow {GROW} ms; {pdst}: 3 frames')


if __name__ == '__main__':
    main()
