#!/usr/bin/env python3
"""F101A animated afterburner (sh_ab_flame.py method: 3-frame op-40 flipbook, see-through shock-ring texture, grows over GROW ms).
Kuoyi 2026-12-25 20:40: "後燃器位置還在舊的位置，移到新的正確位置並製作動態後燃器焰".  The BUC flame (buf 13, 12 points, 20
triangles, CODE 0x4454, called by `12 00` at 0x3bbb after the _PLafterBurner F0 at 0x3ba4) was a slanted Buccaneer cone off-centre of
Kuoyi's widened nozzle rings (x ±8..14, up -4..2 at fwd -36).  New flame = AUR/F14 cross: per engine a vertical sheet x = ±CX and a
horizontal sheet up = CZ, both windings, from the nozzle (fwd NOZ) to TAIL; own vertex slots 760.. (u16 indices, clear of body/gear).
usage: f101_flame.py IN.SH IN.PIC OUT.SH OUT.PIC faces.json [--grow 3000]"""
import os, sys, json, struct
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H0, os.path.join(H0, '../..'), '/home/user/FAoutput/tools/shgen']
from sh_subdivide import pe_sections, insert_blocks
from ab_flame_tex import frame
from sh_ab_flame import read_pic, put
import numpy as np
from PIL import Image, ImageDraw
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
F0, CALL, OLD = 0xF39, 0xF50, 0x2BEE     # LOD0 flame (buf 10: x ±5 cross at fwd -62..-90 under the boom, never morphed)
OLD_N, OLD_SLOT, OLD_NF, OLD_FSZ = 16, 269, 8, 31
CX, CZ, HW = 11, -1, 3            # nozzle centre x (±), up; half width of the sheets (nozzle ring radius)
NOZ, TAIL = -36, -84              # 48 long (old BUC cone 22)
SLOT = 760
FL = 0x064C                       # u16 idx, i8 plane point, backface, textured, 16-bit UV (F18 flame flags); colour 0 = FF transparent
HUBS = [(56, 35.5, 11), (155, 14.5, 11.5)]
def free_slots(tex, faces, n=3, W=41, H=61):
    h, w = tex.shape; used = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(used)
    for f in faces:
        if f['uv']: dr.polygon([tuple(map(float, x)) for x in f['uv']], fill=1, outline=1)
    for u, v, r in HUBS: dr.ellipse([u - r - 2, v - r - 2, u + r + 2, v + r + 2], fill=1)
    U = np.array(used).astype(bool)                 # texels no face uses (swatches are used by faces)
    out = []
    for v0 in range(0, h - H, 2):
        for u0 in range(0, w - W, 2):
            if len(out) == n: return out
            if not U[v0:v0 + H, u0:u0 + W].any():
                out.append((u0, v0)); U[v0:v0 + H, u0:u0 + W] = True
    return out
def main():
    src, psrc, dst, pdst, fj = sys.argv[1:6]
    GROW = int(sys.argv[7]) if len(sys.argv) > 7 and sys.argv[6] == '--grow' else 0
    faces = [f for f in json.load(open(fj)) if not OLD <= f['o'] < OLD + 400]   # old flame art becomes free
    pb = bytearray(open(psrc, 'rb').read()); P = read_pic(pb)
    from f18m import pic_load
    _, _, tex = pic_load(psrc)
    for FW, FH in ((41, 61), (31, 51), (25, 45), (21, 41)):      # BUC PIC is crowded: largest frame size that fits 3 times
        SL = free_slots(tex, faces, 3, FW, FH)
        if len(SL) == 3: break
    assert len(SL) == 3, 'no PIC room for 3 flame frames'
    for k, (fu, fv) in enumerate(SL):
        F0r = frame(k)                                         # 41x61 art, nearest-resampled to the slot size
        F = [[F0r[r * 61 // FH][a * 41 // FW] for a in range(FW)] for r in range(FH)]
        for r in range(FH):
            for a in range(FW): put(pb, P, fu + a, fv + r, F[r][a])
    print('flame frames', FW, 'x', FH, 'at', SL)
    # vertices [x, fwd, up]
    V = []
    for sx in (1, -1):
        x = CX * sx
        V += [[x, NOZ, CZ - HW], [x, NOZ, CZ + HW], [x, TAIL, CZ + HW], [x, TAIL, CZ - HW],          # vertical sheet
              [x - HW, NOZ, CZ], [x + HW, NOZ, CZ], [x + HW, TAIL, CZ], [x - HW, TAIL, CZ]]          # horizontal sheet
    quads = []
    for e in (0, 8):
        for q in ((0, 1, 2, 3), (4, 5, 6, 7)):
            q = [e + i for i in q]; quads += [q, q[::-1]]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    assert c[CALL:CALL + 2] == b'\x12\x00' and CALL + 4 + struct.unpack_from('<h', c, CALL + 2)[0] == OLD
    assert c[OLD] == 0x82 and struct.unpack_from('<HH', c, OLD + 2) == (OLD_N, OLD_SLOT * 8)
    assert c[F0:F0 + 2] == b'\xf0\x00' and c[F0 + 12] == 0x68 and c[F0 + 17] == 0x68 and c[F0 + 22] == 0xC3
    thunk = struct.unpack_from('<I', c, F0 + 18)[0]
    old_len = 6 + 6 * OLD_N + OLD_NF * OLD_FSZ; assert c[OLD + old_len] == 0x1E
    vb = struct.pack('<BBHH', 0x82, 0, len(V), SLOT * 8) + b''.join(struct.pack('<3h', *v) for v in V)
    def face_bytes(q, slot):
        Pq = np.array([V[i] for i in q], float); N = np.zeros(3)
        for k in range(4): N += np.cross(Pq[k], Pq[(k + 1) % 4])
        N = -N / np.linalg.norm(N) * 32767; ctr = Pq.mean(0)
        out = bytearray(b'\xfc') + struct.pack('<HH', FL, 0) + struct.pack('<3h', *(int(round(t)) for t in (N[0], N[2], N[1])))
        out += struct.pack('<3b', int(round(ctr[0])), int(round(ctr[2])), int(round(ctr[1]))) + b'\x04'
        out += struct.pack('<4H', *(SLOT + i for i in q))
        vert = len({V[i][0] for i in q}) == 1; ax = 2 if vert else 0
        lo = min(V[i][ax] for i in q); hi = max(V[i][ax] for i in q); fu, fv = SL[slot]
        for i in q:
            t = 1 if V[i][1] == NOZ else 0; s = (V[i][ax] - lo) / (hi - lo)
            out += struct.pack('<HH', round(fu + (FW - 1) * s), round(fv + (FH - 1) * t))
        return out
    tail = bytes(c).find(SIG)
    blk = bytearray(vb)
    for q in quads:
        at = tail + len(blk); fb = [face_bytes(q, k) for k in range(3)]
        L = [len(fb[0]) + 4, len(fb[1]) + 4, len(fb[2])]
        start = [at + 10, at + 10 + L[0], at + 10 + L[0] + L[1]]; nxt_node = at + 10 + sum(L)
        node = bytearray(b'\x40\x00\x03\x00')
        for k in range(3): node += struct.pack('<h', start[k] - (at + 4 + 2 * k))
        blk += node
        for k in range(3):
            blk += fb[k]
            if k < 2:
                j = tail + len(blk); blk += b'\x48\x00' + struct.pack('<h', nxt_node - (j + 4))
        assert tail + len(blk) == nxt_node
    blk += b'\x1e'
    tramp = b''
    if GROW:     # same x86 as sh_ab_flame.py --grow: flame grows 15% -> 100% over GROW ms after lighting
        while len(blk) % 4: blk += b'\x00'
        TBL = tail + len(blk); blk += bytes(32 * 16)
        tails = [tail + 6 + 6 * i + 2 for i, v in enumerate(V) if v[1] == TAIL]
        LEN = NOZ - TAIL
        def asm_src(Lpos):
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
        b0 = bytes(ks.asm(asm_src(0), 0)[0]); Lpos = OLD + 2 + 2 + 5
        tramp = bytes(ks.asm(asm_src(Lpos), 0)[0]); assert len(tramp) == len(b0) and tramp[2] == 0xE8
    room = nxt - code['va'] - len(c)
    if len(blk) > room: sys.exit(f'no room: need {len(blk)}, have {room}')
    L = len(blk); pp = OLD + 2 + len(tramp)
    c[OLD:pp + 11] = b'\xf0\x00' + tramp + b'\x68' + struct.pack('<I', code['va'] + tail) + b'\x68' + struct.pack('<I', thunk + L) + b'\xc3'
    assert pp + 11 <= OLD + old_len
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=(pp + 1 - tail, pp + 6 - tail))
    assert len(out) < 65536
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print(f'{dst}: flame block {len(blk)} B (room {room}), length {LEN if GROW else NOZ - TAIL}, file {len(out)} B')
if __name__ == '__main__': main()
