#!/usr/bin/env python3
"""Deck crew drawn by the carrier HULL SH, the CVN68 way (tools/shgen/cvn/nimzt_build.py NIMZ_19..33), for ships whose
island is a factory one (CVN70 = stock Nimitz, CVN64 = stock Kitty Hawk).

Kuoyi 2026-12-26: "CVN70 的艦上沒有人 ... 能否直接搬到 CVN70.SH 中" + "CVN64 也要讓甲板上有人".

What it is (same as CVN68T.SH): every crewman is a camera-facing sprite (SH op EA, as in the factory CATGUY.SH) of the
factory catapult crewman (CATF/CATB.PIC cells, cvn/ref/catguy.npz) with the jersey recoloured by job (yellow directors,
green hook-up / arresting gear, brown plane captains, red ordnance, blue tractor crew, white safety / LSO); front or
back picture chosen from the eye position each frame; walkers pace between two spots (3.3 vu/s). Each sprite has the
NIMZ_19 guard (EA divides by the depth with no overflow check: skip it unless depth > 16 and |x|,|y| < 8 depth).

Why in the hull: the factory islands (NIMZT/KITTT) are FA's own shapes; the hull is drawn tilted by the rough-sea code,
so the crew stand on the moving deck with no extra code. Drawn after the whole high LOD (with the wires, ship_wires.py
`extra`), only while the eye is above the deck; the island SH is drawn after the carrier, so crew behind it are hidden.

Texture: the crew cells (8 jobs x front/back, 30 x 54 px) are ADDED to the hull PIC as 108 new rows at the start of its
row table (FA counts a texture v from the last row, so the old rows keep their v; checked with fa_render, diff 0).

usage (from a ship script):  from ship_crew import crew_extra, pic_add
        ship_wires.build(d, ends=..., extra=crew_extra(CREW, zdeck, tile_v0, tex))  ;  pic_add(PIC_IN, PIC_OUT)"""
import os, sys, math, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'glb2sh'))
REPO = os.path.join(HERE, '..', '..', '..')

CATGUY = dict(np.load(os.path.join(HERE, '..', 'cvn', 'ref', 'catguy.npz')))   # 54 x 30 cells, 255 = transparent
CT_H, CT_W = 54, 30
JOBS = ['Y', 'G', 'R', 'B', 'W', 'N', 'P', 'Yw']
SPR_W, SPR_H = 1, 2                 # EA half width / half height (vu): 1.6 m tall, as CVN68
SPR_VTX = 899                       # scratch vertex slot
WALK = 3.3                          # vu per second
EYE = 0x51cdaa                      # eye - object origin (model units): x, up, fwd
CLOCK = 0x552928
JERSEY = [0xab] + list(range(0xb8, 0xc0))
RAMP = dict(G=[0xa7, 0xa6, 0xa5, 0xa5], R=[0xb1, 0xb2, 0xa1, 0xa1], B=[0xaa, 0xaa, 0xa9, 0xa8],
            W=[0x95, 0x93, 0x91, 0x90], N=[0x5d, 0x5c, 0x5a, 0x58])


def crew_recolor(a, key):
    a = a.copy()
    if key == 'Y': return a
    pal = open(os.path.join(REPO, 'PIC', 'PALETTE.PAL'), 'rb').read()
    lum = {i: pal[3 * i] + pal[3 * i + 1] for i in JERSEY}
    order = sorted(JERSEY, key=lum.get)
    rank = {i: min(3, k * 4 // len(order)) for k, i in enumerate(order)}
    for i in JERSEY:
        a[a == i] = RAMP[key][rank[i]]
    return a


def tile(key, h0):
    """(u front, u back, v top) of a job's cells; h0 = the PIC's old height (first new row's v)"""
    i = JOBS.index(key)
    return i % 4 * 60, i % 4 * 60 + 30, h0 + i // 4 * CT_H


def cells():
    """the 108 x 256 block (image rows top first) with the crew cells; 255 = transparent"""
    img = np.full((2 * CT_H, 256), 255, np.uint8)
    for i, k in enumerate(JOBS):
        if k == 'P': continue                                           # (CVN68's purple slot: unused)
        uf, ub, r = tile(k, 0)
        pose = 'wave' if k == 'Yw' else 'stand'
        img[r:r + CT_H, uf:uf + CT_W] = crew_recolor(CATGUY[pose + '_f'], k[0])
        img[r:r + CT_H, ub:ub + CT_W] = crew_recolor(CATGUY[pose + '_b'], k[0])
    return img


def pic_add(src, dst):
    """add the crew cells to a format-0 256-wide PIC; returns the old height (= v of the first new image row)"""
    b = open(src, 'rb').read()
    fmt, w, h = struct.unpack_from('<HII', b, 0); po = struct.unpack_from('<I', b, 10)[0]
    ro, rs = struct.unpack_from('<II', b, 0x22)
    assert fmt == 0 and w == 256 and rs == 4 * h
    offs = struct.unpack_from('<%dI' % h, b, ro)
    old = np.array([np.frombuffer(b[o:o + 256], np.uint8) for o in offs])
    a = np.concatenate([cells()[::-1], old], 0); H = a.shape[0]
    hd = bytearray(b[:po])
    struct.pack_into('<I', hd, 6, H); struct.pack_into('<I', hd, 14, 256 * H); struct.pack_into('<II', hd, 0x22, po + 256 * H, 4 * H)
    open(dst, 'wb').write(bytes(hd) + a.tobytes() + b''.join(struct.pack('<I', po + 256 * r) for r in range(H)))
    return h


def period(c):
    d = math.hypot(c[2][0] - c[1][0], c[2][1] - c[1][1])
    return max(9, int(math.ceil(math.log2(2 * d / WALK * 256))))


def crew_extra(CREW, zdeck, h0, tex):
    """ship_wires.build(extra=...) callback. CREW = [(job, (x0, f0), (x1, f1), phase ticks)] in hull SH units,
    zdeck = deck height, h0 = pic_add() result, tex = the hull texture name (E2, set again before the sprites)"""
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    asm = lambda src, at=0: bytes(ks.asm('\n'.join(l.strip() for l in src.splitlines() if l.strip()), at)[0])

    def extra(a, th):
        Lspr = [a.new('SP') for _ in CREW]
        Lres, Lnone, Lend = a.new('CR'), a.new('CN'), a.new('CE')
        a.emit(b'\xF0\x00\xE8\x00\x00\x00\x00'); pop_at = a.here()
        a.emit(b'\x5B')                                          # pop ebx (ebx = VA of this pop)
        # eye below the deck: no crew (the hull would hide them); else move them / pick front or back pictures
        a.emit(asm(f"movsx eax, word ptr [{EYE + 2:#x}]\ncmp eax, {zdeck}"))
        a.emit(b'\x0F\x8C'); a.rel32_to(Lnone)                  # jl none
        loop = f"""
            pushad
            lea esi, [ebx + 0x12345678]
            mov ecx, {len(CREW)}
        nxt:
            push ecx
            movsx eax, word ptr [esi + 8]
            movsx edx, word ptr [esi + 10]
            movsx edi, word ptr [esi + 30]
            movsx ebp, word ptr [esi + 32]
            cmp byte ptr [esi + 25], 0
            je still
            mov ecx, dword ptr [{CLOCK:#x}]
            add ecx, dword ptr [esi + 16]
            and ecx, dword ptr [esi + 20]
            mov eax, dword ptr [esi + 20]
            inc eax
            shr eax, 1
            movsx edi, word ptr [esi + 12]
            movsx ebp, word ptr [esi + 14]
            cmp ecx, eax
            jl outw
            neg ecx
            add ecx, dword ptr [esi + 20]
            inc ecx
            neg edi
            neg ebp
        outw:
            movsx eax, word ptr [esi + 12]
            imul eax, ecx
            movsx edx, word ptr [esi + 14]
            imul edx, ecx
            mov cl, byte ptr [esi + 24]
            sar eax, cl
            sar edx, cl
            movsx ecx, word ptr [esi + 8]
            add eax, ecx
            movsx ecx, word ptr [esi + 10]
            add edx, ecx
        still:
            mov ecx, dword ptr [esi]
            mov word ptr [ebx + ecx], ax
            mov word ptr [ebx + ecx + 2], dx
            movsx ecx, word ptr [{EYE:#x}]
            sub ecx, eax
            imul ecx, edi
            movsx eax, word ptr [{EYE + 4:#x}]
            sub eax, edx
            imul eax, ebp
            add eax, ecx
            movzx ecx, word ptr [esi + 26]
            test eax, eax
            jge front
            movzx ecx, word ptr [esi + 28]
        front:
            mov eax, dword ptr [esi + 4]
            mov word ptr [ebx + eax], cx
            mov word ptr [ebx + eax + 4], cx
            add ecx, {CT_W - 1}
            mov word ptr [ebx + eax + 8], cx
            mov word ptr [ebx + eax + 12], cx
            add esi, 36
            pop ecx
            dec ecx
            jnz nxt
            popad
        """
        code = asm(loop)
        k = code.index(struct.pack('<I', 0x12345678)); tab_fix = len(a.b) + k
        a.emit(code)
        a.f0_resume(Lres, th)
        a.emit(b'\xF0\x00'); a.label(Lnone); a.f0_resume(Lend, th)   # (unreached F0 header; Lnone = x86 entry)
        a.label(Lres)
        a.emit(b'\xE2\x00' + tex.encode().ljust(14, b'\0'))
        for L in Lspr: a.call(L)
        a.label(Lend)
        a.ret()
        vrel, uvrel = [], []
        for ci, c in enumerate(CREW):
            uf, ub, r0 = tile(c[0], h0)
            a.label(Lspr[ci])
            vrel.append(a.here() + 6 - pop_at)
            a.emit(struct.pack('<BBHH3h', 0x82, 0, 1, SPR_VTX * 8, int(c[1][0]), int(c[1][1]), int(zdeck) + SPR_H))
            vb, vt = r0 + CT_H - 1, r0
            uvrel.append(a.here() + 4 - pop_at)
            a.emit(struct.pack('<BBH8H', 0xE4, 0, 4, uf, vb, uf, vt, uf + CT_W - 1, vt, uf + CT_W - 1, vb))
            a.emit(b'\xF0\x00\xE8\x00\x00\x00\x00\x5B\xE9'); a.rel.append((len(a.b), 'CRSPRG', 'r32')); a.b += b'\0\0\0\0'
            a.emit(b'\xEE\x00')
            a.emit(struct.pack('<BBHhh', 0xEA, 0, SPR_VTX * 8, SPR_W, SPR_H))
            a.ret()
        TV = 0x515F90 + SPR_VTX * 8
        grd = f"""
            push ecx
            movsx eax, word ptr [{TV + 4:#x}]
            cmp eax, 16
            jle skip
            shl eax, 3
            movsx ecx, word ptr [{TV:#x}]
            mov edx, ecx
            sar edx, 31
            xor ecx, edx
            sub ecx, edx
            cmp ecx, eax
            jge skip
            movsx ecx, word ptr [{TV + 2:#x}]
            mov edx, ecx
            sar edx, 31
            xor ecx, edx
            sub ecx, edx
            cmp ecx, eax
            jge skip
            lea eax, [ebx + 6]
            jmp go
        skip:
            lea eax, [ebx + 16]
        go:
            pop ecx
            push eax
        """
        a.label('CRSPRG')
        a.emit(asm(grd))
        a.emit(b'\x68'); a.abs32(th); a.emit(b'\xC3')
        tab_at = a.here()
        struct.pack_into('<i', a.b, tab_fix, tab_at - pop_at)
        for ci, c in enumerate(CREW):
            uf, ub, r0 = tile(c[0], h0)
            (x0, f0), (x1, f1) = c[1], c[2]
            dx, df = x1 - x0, f1 - f0
            mv = (dx, df) != (0, 0)
            kk = period(c) if mv else 9
            fx, ff = (0, -1) if abs(x0) < 10 else (-int(np.sign(x0)), 0)      # standing: face inboard
            a.emit(struct.pack('<ii4hiiBB4h2x', vrel[ci], uvrel[ci], x0, f0, dx, df, c[3], (1 << kk) - 1, kk - 1, int(mv), uf, ub, fx, ff))
    return extra


def main(argv):
    """python3 ship_crew.py IN.SH OUT.SH PIC_IN PIC_OUT TEX ZDECK CREW.py --ends "xa,fa,xb,fb;..."
    IN.SH = after wake_curve (instead of ship_wires.py: wires + crew in one insert); CREW.py defines CREW = [...]"""
    import importlib.util
    sys.path.insert(0, os.path.join(HERE, '..', 'ship_wires')); sys.path.insert(0, os.path.join(HERE, '..'))
    import ship_wires
    src, dst, pin, pout, tex, zd, crew_py = argv[:7]
    ends = argv[argv.index('--ends') + 1]
    E = [tuple(float(v) for v in w.split(',')) for w in ends.split(';')]
    E = [((w[0], w[1]), (w[2], w[3])) for w in E]
    spec = importlib.util.spec_from_file_location('crew', crew_py); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    h0 = pic_add(pin, pout)
    out, info = ship_wires.build(open(src, 'rb').read(), ends=E, extra=crew_extra(m.CREW, int(zd), h0, tex))
    open(dst, 'wb').write(out)
    print(dst, len(out), 'crew', len(m.CREW), info)


if __name__ == '__main__':
    main(sys.argv[1:])
