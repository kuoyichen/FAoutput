#!/usr/bin/env python3
"""Mirage 2000 (M2K5) animated afterburner = f16_flame.py with the MR5 settings.
Stock MR5 flame: AB F0 switch 0x20f1 -> 12 call 0x2108 -> part 0x4040 (82, 8 pts slots 343-350: horizontal plane up 1 x +-4 +
vertical plane x 0 up -3..6, nozzle fwd -53 -> tail -82, 4 faces under 6C nodes, picture u146-187 v237-349). LOD1 flame kept.
New: 29 -> 34 long (TAIL -87), same cross, 3-frame animation, grows in 3 s.  Frames in free texels (FLAME_SLOTS=auto,\nthe default; on the stock picture: (u144 v236), (u95 v226), (u0 v0 turned)).
--- original F-16 notes ---
F-16 animated afterburner (Kuoyi 2026-12-28, stage 1; method of sh_ab_flame.py, F-15 settings: 3 frames, grows in 3 s).
Stock F16 flame (F16_8 offsets): AB F0 switch -> 12 call 0x3ed0 -> part 0x5558 (82, 12 pts: vertical cross plane x 0 up -5..6 +
horizontal hexagon up 1, nozzle fwd -61 -> tail -108, 6 faces, one static picture u209-253 v307-429).
New: part start -> F0 trampoline (grow x86: tail points slide from 15 % to full length in GROW ms after lighting) -> new block
at the CODE end: same cross (vertical x 0 up -5..6, horizontal x -5..5 up 1), nozzle -61 -> TAIL, 4 faces (both sides of
both planes) each in a `40 00 03` 3-frame switch. Frames from ab_flame_tex.frame(): two in the old flame picture area
(u210 v307 / v368), the third turned 90 deg at u72 v145 (all unused 0xFF texels).
usage: m2k_flame.py IN.SH IN.PIC OUT.SH OUT.PIC"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
sys.path.insert(0, SG)
from sh_subdivide import pe_sections, insert_blocks
from ab_flame_tex import frame
from sh_ab_flame import read_pic, put

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
CALL, OLD = 0x2108, 0x4040
OLD_END = 0x4132                 # LOD1 starts here
GADGET = CALL - 23
NOZ, TAIL = -53, int(os.environ.get('TAIL', '-87'))      # 29 stock -> 34 (F-15 ratio)
GROW = int(os.environ.get('GROW', '3000'))
FL = 0x064C
SLOTS = [(144, 236, False), (95, 226, False), (0, 0, True)]
VB = [(0, NOZ, 6), (0, NOZ, -3), (0, TAIL, -3), (0, TAIL, 6), (-4, NOZ, 1), (4, NOZ, 1), (4, TAIL, 1), (-4, TAIL, 1)]
FACES = [[0, 1, 2, 3], [3, 2, 1, 0], [4, 5, 6, 7], [7, 6, 5, 4]]
T0 = int(os.environ.get('FLAME_SLOT', '760'))                      # vertex slots of the new block (scratch; parts use their own)


def free_slots(pb, P):
    """3 frame places (41 x 61 texels, the third may be turned) in unused (0xFF) texels; the stock flame picture
    (u146-187 v237-349, replaced by this flame) counts as free"""
    import numpy as np
    w, h, rows = P
    a = np.array([[pb[rows[h - 1 - v] + u] for u in range(w)] for v in range(h)])      # a[v, u], v from the bottom
    a[237:350, 146:188] = 255
    S = np.pad((a == 255).astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    ok = lambda v, u, hh, ww: S[v + hh, u + ww] - S[v, u + ww] - S[v + hh, u] + S[v, u] == hh * ww
    pick = []
    for hh, ww, rot in ((61, 41, False), (41, 61, True)):
        for v in range(0, h - hh + 1):
            for u in range(0, w - ww + 1):
                if len(pick) == 3: return [(u_, v_, r_) for v_, u_, hh_, ww_, r_ in pick]
                if ok(v, u, hh, ww) and all(v + hh <= pv or pv + ph <= v or u + ww <= pu or pu + pw <= u
                                            for pv, pu, ph, pw, _ in pick):
                    pick.append((v, u, hh, ww, rot))
    assert len(pick) == 3, pick
    return [(u_, v_, r_) for v_, u_, hh_, ww_, r_ in pick]


def main():
    global SLOTS
    src, psrc, dst, pdst = sys.argv[1:5]
    pb = bytearray(open(psrc, 'rb').read()); P = read_pic(pb)
    if os.environ.get('FLAME_SLOTS', 'auto') == 'auto':
        SLOTS = free_slots(pb, P); print('  flame frames at', SLOTS)
    for k, (fu, fv, rot) in enumerate(SLOTS):
        Fr = frame(k)
        for r in range(61):
            for a in range(41):
                if rot: put(pb, P, fu + r, fv + a, Fr[r][a])
                else: put(pb, P, fu + a, fv + r, Fr[r][a])

    def uv(slot, t, s):
        fu, fv, rot = SLOTS[slot]
        return (fu + 60 * t, fv + 40 * s) if rot else (fu + 40 * s, fv + 60 * t)

    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 1800:
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    assert c[CALL:CALL + 2] == b'\x12\x00' and CALL + 4 + struct.unpack_from('<h', c, CALL + 2)[0] == OLD
    n0 = struct.unpack_from('<H', c, OLD + 2)[0]; assert c[OLD] == 0x82 and n0 == 8
    old_end = OLD + 6 + 6 * n0
    while c[old_end] == 0xFC: old_end += {0x64C: 0}.get(0, 0) + 1; break
    assert c[GADGET:GADGET + 5] == b'\xf0\x00\x66\x83\x3d' and c[GADGET + 17] == 0x68
    thunk = struct.unpack_from('<I', c, GADGET + 18)[0]
    tail = bytes(c).find(SIG)
    blk = bytearray(struct.pack('<BBHH', 0x82, 0, len(VB), T0 * 8) + b''.join(struct.pack('<3h', *v) for v in VB))

    def face_bytes(idx, slot):
        Pp = [VB[i] for i in idx]
        nrm = [0, 0, 0]
        Q = [(p[0], p[2], p[1]) for p in Pp]
        for k in range(4):
            a, b = Q[k], Q[(k + 1) % 4]
            nrm[0] += (a[1] - b[1]) * (a[2] + b[2]); nrm[1] += (a[2] - b[2]) * (a[0] + b[0]); nrm[2] += (a[0] - b[0]) * (a[1] + b[1])
        L = max(abs(v) for v in nrm) or 1
        nn = [round(32767 * v / (sum(x * x for x in nrm) ** 0.5)) for v in nrm]
        cx = sum(p[0] for p in Pp) // 4; cu = sum(p[2] for p in Pp) // 4
        out = bytearray(struct.pack('<BHBB', 0xFC, FL, 0, 0)) + struct.pack('<3h', *nn) + struct.pack('<3b', cx, cu, (NOZ + TAIL) // 2)
        out += bytes([4]) + struct.pack('<4H', *[T0 + i for i in idx])
        vert = len({p[0] for p in Pp}) == 1
        ax = 2 if vert else 0
        lo = min(p[ax] for p in Pp); hi = max(p[ax] for p in Pp)
        for p in Pp:
            out += struct.pack('<HH', *(round(x) for x in uv(slot, 1 if p[1] == NOZ else 0, (p[ax] - lo) / (hi - lo))))
        return out
    # face header layout like the stock flame faces: FC fl(2) col(1) ?(1) normal(3h) point(3b)
    stock = bytes(c[0x4083:0x4083 + 14])          # first stock flame face (after the 6C node)
    assert stock[0] == 0xFC and struct.unpack_from('<H', stock, 1)[0] == FL
    for idx in FACES:
        at = tail + len(blk)
        fb = []
        for k in range(3):
            f = bytearray(face_bytes(idx, k)); f[3:5] = stock[3:5]; fb.append(bytes(f))
        L = [len(fb[0]) + 4, len(fb[1]) + 4, len(fb[2])]
        start = [at + 10, at + 10 + L[0], at + 10 + L[0] + L[1]]
        nxt_node = at + 10 + sum(L)
        node = bytearray(b'\x40\x00\x03\x00')
        for k in range(3): node += struct.pack('<h', start[k] - (at + 4 + 2 * k))
        blk += node
        for k in range(3):
            blk += fb[k]
            if k < 2:
                j = tail + len(blk); blk += b'\x48\x00' + struct.pack('<h', nxt_node - (j + 4))
        assert tail + len(blk) == nxt_node
    blk += b'\x1e'
    while len(blk) % 4: blk += b'\x00'
    TBL = tail + len(blk); blk += bytes(32 * 16)
    tails = [tail + 6 + 6 * i + 2 for i, v in enumerate(VB) if v[1] == TAIL]
    LEN = NOZ - TAIL

    def src_asm(Lpos):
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
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    Lpos = OLD + 2 + 2 + 5
    body = bytes(ks.asm(src_asm(Lpos), 0)[0]); assert body[2] == 0xE8
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    L = len(blk)
    pp = OLD + 2 + len(body)
    tr = b'\xf0\x00' + body + b'\x68' + struct.pack('<I', code['va'] + tail) + b'\x68' + struct.pack('<I', thunk + L) + b'\xc3'
    assert OLD + len(tr) <= OLD_END - 4, len(tr)
    c[OLD:OLD + len(tr)] = tr
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=(pp + 1 - tail, pp + 6 - tail))
    from f18_gear import shrink_reloc
    out = shrink_reloc(out); assert len(out) < 65536
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print(f'{dst}: flame block {len(blk)} B (room {room}), {NOZ - TAIL} long, file {len(out)} B')


if __name__ == '__main__':
    main()
