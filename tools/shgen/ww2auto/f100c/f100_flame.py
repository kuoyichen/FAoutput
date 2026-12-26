#!/usr/bin/env python3
"""F100C_4: afterburner flame + F-8 nozzle glow disc at the real F-100C nozzle (Kuoyi 2026-12-26:
"在正確的噴口位置畫後燃器焰，拿F-8的噴口黃色圓形貼圖與噴焰來用").

The ww2auto F100C.SH has no afterburner at all (no _PLafterBurner import, no flame).  This adds:
  * the _PLafterBurner import (f35/f35_imports.add_imports: new ff25 thunk, reloc)
  * PIC: 61 new rows at the bottom of _F100C.PIC holding the 3 F-8 flame frames (ab_flame_tex.frame, the same art as
    _F8.PIC (160,267)/(208,274)/(133,0)) and a copy of the F-8 nozzle glow disc texture (_F8.PIC u 55..106 v 146..202)
  * one flame leaf (F0: grow 15% -> 100% over GROW ms per aircraft, then draw only while _PLafterBurner == 1):
    82 (8 cross points + 4 disc points, slots SLOT..), F-8/F-14 cross (vertical sheet x 0 up -3..4, horizontal sheet
    up 1 x +-4, both windings, nozzle fwd NOZ -> TAIL) as 3-frame op-40 groups, and the glow disc (diamond with the F-8
    disc UVs, faces backward) just behind the nozzle end
  * draw order (no z-buffer in FA): the root 06 node becomes an F0 jump to node N1 (F100C_5; F100C_4 wrote the jump over the
    20 bytes after the main LOD entry, which are box data, and the plane exploded at mission start) (eye behind the nozzle plane: the whole aircraft first and the flame last, else the flame first and the aircraft
    over it); the aircraft branch is a copy of the root node whose children are F0 jumps to the original subtrees.
Nozzle (Kuoyi's edit1): last ring fwd -66, x +-4, up -4..5, cone tip (0,-67,1).
usage: f100_flame.py IN.SH IN.PIC F8.PIC OUT.SH OUT.PIC [--nogrow]"""
import os, sys, struct
H0 = os.path.dirname(os.path.abspath(__file__))
SG = os.path.normpath(os.path.join(H0, '..', '..'))
sys.path[:0] = [SG, os.path.join(SG, 'f35')]
from sh_subdivide import pe_sections, insert_blocks, main_lod
from sh_ab_flame import read_pic, pix
from ab_flame_tex import frame
from f35_imports import add_imports, thunks
import numpy as np
import keystone
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
NOZ, TAIL, GROW = -66, -122, 3000          # F-8: ring radius ~5.2, 67 long -> F-100C ring ~4.3: 56 long
DISC_F = -67                               # glow disc plane, 1 behind the ring (F-8: ring -79, disc -80)
HX, VZ0, VZ1, CZ = 4, -3, 4, 1             # horizontal sheet half width / vertical sheet up range / horizontal sheet up
SLOT = 474                                 # body 0..473; parts reuse 474.. later (flame faces are drawn right after its 82)
FL = 0x064C                                # u16 idx, i8 plane point, backface, textured, u16 UV; colour 0 = FF transparent
FW, FH = 41, 61
DISC_UV = [(83, 149), (58, 174), (80, 199), (103, 176)]          # F-8 disc (F8_20 face 0xe783): bottom, left, top, right
DU0, DV0, DW, DH = 55, 146, 52, 57                                # F-8 texture area copied
ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)


def pic_rows_append(b, n):
    """append n rows (0xFF) at the bottom (v = h .. h+n-1) of a format-0 PIC; returns new bytes"""
    fmt, W, H, po, ps, pao, pas = struct.unpack_from('<HIIIIII', b, 0)
    rt = struct.unpack_from('<I', b, 0x22)[0]
    assert fmt == 0 and ps == W * H
    P = read_pic(b)
    img = [bytes(b[P[2][H - 1 - v]:P[2][H - 1 - v] + W]) for v in range(H)] + [b'\xff' * W] * n
    H2 = H + n; assert H2 <= 1024
    po2 = 0x40; rt2 = po2 + W * H2; pal2 = rt2 + 4 * H2
    hdr = bytearray(b[:0x40]); struct.pack_into('<HIIIIII', hdr, 0, 0, W, H2, po2, W * H2, pal2, pas)
    struct.pack_into('<II', hdr, 0x22, rt2, 4 * H2)
    body = b''.join(img[H2 - 1 - r] for r in range(H2))
    table = b''.join(struct.pack('<I', po2 + r * W) for r in range(H2))
    return bytearray(bytes(hdr) + body + table + bytes(b[pao:pao + pas])), H


def main():
    src, psrc, f8pic, dst, pdst = sys.argv[1:6]; nogrow = '--nogrow' in sys.argv
    # ---- PIC ----
    pb, V0 = pic_rows_append(bytearray(open(psrc, 'rb').read()), FH)
    P = read_pic(pb); W = P[0]
    put = lambda u, v, k: pb.__setitem__(P[2][P[1] - 1 - v] + u, k)
    SL = [(k * FW, V0) for k in range(3)]
    for k, (fu, fv) in enumerate(SL):
        F = frame(k)
        for r in range(FH):
            for a in range(FW): put(fu + a, fv + r, F[r][a])
    f8 = open(f8pic, 'rb').read(); P8 = read_pic(f8)
    DU, DV = 3 * FW + 2, V0
    assert DU + DW <= W and DH <= FH
    for v in range(DH):
        for u in range(DW): put(DU + u, DV + v, pix(f8, P8, DU0 + u, DV0 + v))
    disc_uv = [(u - DU0 + DU, v - DV0 + DV) for u, v in DISC_UV]
    # ---- geometry [x, fwd, up] ----
    V = [[0, NOZ, VZ0], [0, NOZ, VZ1], [0, TAIL, VZ1], [0, TAIL, VZ0],
         [-HX, NOZ, CZ], [HX, NOZ, CZ], [HX, TAIL, CZ], [-HX, TAIL, CZ],
         [0, DISC_F, -6], [-6, DISC_F, 1], [0, DISC_F, 7], [6, DISC_F, 1]]           # disc: bottom, left, top, right
    quads = []
    for q in ((0, 1, 2, 3), (4, 5, 6, 7)): quads += [list(q), list(q[::-1])]

    def head(q):
        Pq = np.array([V[i] for i in q], float); N = np.zeros(3)
        for k in range(len(q)): N += np.cross(Pq[k], Pq[(k + 1) % len(q)])
        N = -N / np.linalg.norm(N) * 32767; ctr = Pq.mean(0)
        out = bytearray(b'\xfc') + struct.pack('<HH', FL, 0) + struct.pack('<3h', *(int(round(t)) for t in (N[0], N[2], N[1])))
        out += struct.pack('<3b', int(round(ctr[0])), int(round(ctr[2])), int(round(ctr[1]))) + bytes([len(q)])
        return out + struct.pack(f'<{len(q)}H', *(SLOT + i for i in q))

    def face_bytes(q, slot):
        out = head(q)
        vert = len({V[i][0] for i in q}) == 1; ax = 2 if vert else 0
        lo = min(V[i][ax] for i in q); hi = max(V[i][ax] for i in q); fu, fv = SL[slot]
        for i in q:
            t = 1 if V[i][1] == NOZ else 0; s = (V[i][ax] - lo) / (hi - lo)
            out += struct.pack('<HH', round(fu + (FW - 1) * s), round(fv + (FH - 1) * t))
        return out
    # disc faces backward (seen from behind): order so the stored normal points -fwd
    dq = [8, 9, 10, 11]
    hd = head(dq); n_fwd = struct.unpack_from('<h', hd, 9)[0]
    if n_fwd > 0: dq = dq[::-1]
    disc = head(dq) + b''.join(struct.pack('<HH', *disc_uv[i - 8]) for i in dq)
    assert struct.unpack_from('<h', disc, 9)[0] < 0

    # ---- SH ----
    d = open(src, 'rb').read()
    d, th = add_imports(d, ['_PLafterBurner'])
    d = bytearray(d); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0xC00:
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(d, 0x1000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    th = thunks(d)
    VA0 = code['va']; c = bytearray(d[code['ro']:code['ro'] + code['vs']]); tail = bytes(c).find(SIG)
    AB, THUNK = VA0 + th['_PLafterBurner'], VA0 + th['do_start_interp']
    L0, n0, _, e = main_lod(c)[0]; ENT = e
    while c[ENT] == 0xF6: ENT += 7
    # ww2auto: F6s -> `38 +20` over 20 free bytes -> `38` -> root 06 node (+18: `38` -> 00 end)
    assert c[ENT] == 0x38 and struct.unpack_from('<h', c, ENT + 1)[0] == 20 and c[ENT + 23] == 0x38, c[ENT:ENT + 26].hex()
    ROOT = ENT + 23 + 3 + struct.unpack_from('<h', c, ENT + 24)[0]
    assert c[ROOT] == 0x06 and c[ROOT + 1] == 0 and c[ROOT + 18] == 0x38, c[ROOT:ROOT + 20].hex()
    TA = ROOT + 16 + struct.unpack_from('<h', c, ROOT + 14)[0]; TB = ROOT + 18 + struct.unpack_from('<h', c, ROOT + 16)[0]
    vb = struct.pack('<BBHH', 0x82, 0, len(V), SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in V)
    tail_i = [i for i, v in enumerate(V) if v[1] == TAIL]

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

    def build(L):
        blk = bytearray(); at = {}; relocs = []
        at['seg'] = tail + len(blk); blk += vb
        for q in quads:
            a0 = tail + len(blk); fb = [face_bytes(q, k) for k in range(3)]
            Ls = [len(fb[0]) + 4, len(fb[1]) + 4, len(fb[2])]
            start = [a0 + 10, a0 + 10 + Ls[0], a0 + 10 + Ls[0] + Ls[1]]; nn = a0 + 10 + sum(Ls)
            nd = bytearray(b'\x40\x00\x03\x00')
            for k in range(3): nd += struct.pack('<h', start[k] - (a0 + 4 + 2 * k))
            blk += nd
            for k in range(3):
                blk += fb[k]
                if k < 2:
                    j = tail + len(blk); blk += b'\x48\x00' + struct.pack('<h', nn - (j + 4))
            assert tail + len(blk) == nn
        blk += disc + b'\x1e'
        while len(blk) % 4: blk += b'\x00'
        at['TBL'] = tail + len(blk); blk += bytes(32 * 16)
        tails = [at['seg'] + 6 + 6 * i + 2 for i in tail_i]
        o = tail + len(blk); at['leaf'] = o
        here = o + 2 + 2 + 5
        g = bytes(ks.asm(grow_src(at['TBL'], tails, here), 0)[0]); assert g[2] == 0xE8
        if nogrow: g = b''

        def tx(endva):
            return bytes(ks.asm(f"""
                cmp word ptr [{AB + L}], 1
                jne skip
                push {VA0 + at['seg']}
                push {THUNK + L}
                ret
            skip:
                push {endva}
                push {THUNK + L}
                ret""", 0)[0])
        t0 = tx(0x11111111); endo = o + 2 + len(g) + len(t0); t = tx(VA0 + endo); assert len(t) == len(t0)
        body = b'\xf0\x00' + g + t + b'\x1e'
        for val in (AB + L, VA0 + at['seg'], THUNK + L, VA0 + endo):
            k = 0
            while True:
                k = body.find(struct.pack('<I', val), k)
                if k < 0: break
                relocs.append(o + k - tail); k += 4
        blk += body
        # N1 (eye behind the nozzle plane: A = aircraft first, B = flame last), then 00 = end of object.
        # A = copy of the root 06 node whose two children are F0 jumps to the original subtrees (rel16 can't reach them)
        at['N1'] = tail + len(blk); at['BODY'] = at['N1'] + 20
        o = at['N1']
        blk += struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, -16384, -NOZ) + struct.pack('<hh', at['BODY'] - (o + 16), at['leaf'] - (o + 18)) + b'\x00\x00'
        sA = at['BODY'] + 20; sB = sA + 14
        o = at['BODY']
        blk += bytes(c[ROOT:ROOT + 14]) + struct.pack('<hh', sA - (o + 16), sB - (o + 18)) + b'\x00\x00'
        for tgt, so in ((TA, sA), (TB, sB)):
            blk += b'\xf0\x00\x68' + struct.pack('<I', VA0 + tgt) + b'\x68' + struct.pack('<I', THUNK + L) + b'\xc3\x1e'
            relocs += [so + 3 - tail, so + 8 - tail]
        return blk, at, sorted(set(relocs))
    blk, at, relocs = build(0); L = len(blk); blk, at, relocs = build(L); assert len(blk) == L
    room = nxt - VA0 - len(c); assert L <= room, (L, room)
    # the root 06 node (18 B) becomes an F0 jump to N1; the main LOD entry `38 +20` and the 20 bytes it skips
    # (ww2auto box data, F100C_4 overwrote it -> plane exploded at mission start) stay untouched
    ent = b'\xf0\x00\x68' + struct.pack('<I', VA0 + at['N1']) + b'\x68' + struct.pack('<I', THUNK + L) + b'\xc3'
    f2 = c.find(b'\xf2\x00', 0x40, 0x80); box = f2 + 4 + struct.unpack_from('<h', c, f2 + 2)[0]
    assert not (ROOT < box + 20 and box < ROOT + 18), 'patch would overwrite the F2 box'   # F100C_4 lesson
    c[ROOT:ROOT + 18] = ent + b'\x1e' * (18 - len(ent))
    relocs = relocs + [ROOT + 3 - tail, ROOT + 8 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=tuple(relocs))
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print(f'{dst}: flame block {L} B (room {room}), root {ROOT:#x} entry {ENT:#x}, {len(relocs)} relocs, file {len(out)} B; '
          f'PIC rows {V0} -> {P[1]}, frames {SL}, disc at ({DU},{DV})')


if __name__ == '__main__': main()
