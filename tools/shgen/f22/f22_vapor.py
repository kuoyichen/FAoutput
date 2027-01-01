#!/usr/bin/env python3
"""F-22 high-G vapour cloud over the wing roots (Kuoyi 2026-11-30, his photos of a Raptor in a hard turn).

FA keeps every aircraft's load factor in dword obj+0x19B (G x 256; its own wingtip vapour ribbons show above 4 G),
so the SH can show the cloud by itself, no FA.EXE change:
  * hook: the main root's `12` call (f18_stores chain top T) now calls STUB (F0 trampoline in dead bytes) -> V:
    06 node on the plane up = 1: eye above -> aircraft (F0 jump to T), then cloud; eye below -> cloud, then
    aircraft (the wing hides it).
  * cloud = F0 x86: drawn object's G (obj = [0x553848 + word[0x580BEC]*4], class 4 only) >= G_LO -> small cloud,
    >= G_HI -> full cloud, else nothing.  push target; push do_start_interp; ret (absolute, relocated).
  * each side: 4 crossed sheets (horizontal at up 4, lengthwise at x 23, two crosswise), both windings, stipple
    textures (white 144..146 with transparent texels, like the animated AB flame) in 3 frames switched every frame
    by op 40, so it shimmers.  Far side first (06 node on x = 0).
Usage: imported by f22.py (add_vapor(d, pb) -> new file bytes; pb = PIC bytearray, painted in place)
"""
import math, os, random, struct, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, HERE)
from sh_subdivide import insert_blocks, main_lod
from f14_gear import read_pic, put
from f22_gear import Asm, NODE, free_areas, code_of, SIG
from f22_ab import face_tex, facing, ks_asm
from f22_camo import thunk

OLD_R, STUB = 0x30AC, 0x30C0      # STUB: 13 bytes in the old part's dead bytes (0x30B9..0x3116)
G_LO, G_HI = 0x480, 0x680          # 4.5 G small cloud, 6.5 G full cloud
SLOT = 820                          # vertex slots 820.. (gear 594.., flame 480..)
CEN = (24, 2, 10)                   # cloud centre (x, up, fwd), right side; small cloud = full scaled 0.6 about it
# sheets (right side, world x, up, fwd): corners in texture order (u0v0, u1v0, u1v1, u0v1), texture size
SHEETS = {
    'H': ([(11, 5, 40), (39, 5, 40), (39, 5, -20), (11, 5, -20)], (28, 34)),    # top view: u = x out, v = aft
    'L': ([(23, 18, 40), (23, 18, -20), (23, 0, -20), (23, 0, 40)], (34, 14)),  # side view: u = aft, v = down
    'T1': ([(11, 18, 22), (39, 18, 22), (39, 0, 22), (11, 0, 22)], (28, 14)),   # front view at fwd 22
    'T2': ([(11, 18, 2), (39, 18, 2), (39, 0, 2), (11, 0, 2)], (28, 14)),       # and at fwd 2
}
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def density(name, s, t, rnd):
    """0..1 cloud density at texture coords s, t in 0..1 (s = u, t = v) for one sheet: a soft lumpy blob whose
    edge is pushed in and out by random puffs, so the outline is ragged like the photo, not a rectangle."""
    # Kuoyi 2026-11-30: thin at the LEX / wing-root tip, widening and rising towards the tail
    if name == 'H':            # top view: a wedge from a point at the root tip, fanning out aft
        x, f = s, t                                         # f = 0 at fwd 40, 1 at fwd -20
        w = 0.03 + 0.52 * f
        r = max(abs(x - (0.12 + 0.36 * f)) / w, abs(f - 0.5) / 0.52)
    elif name == 'L':          # side view: a horn from the tip, growing taller aft
        f, h = s, 1 - t
        top = 0.04 + 0.90 * f ** 1.1
        r = max(h / top, abs(f - 0.5) / 0.52)
    else:                      # cross sections: small forward (T1, fwd 22), big aft (T2, fwd 2)
        x, h = s, 1 - t
        cx, hw, top = (0.20, 0.16, 0.28) if name == 'T1' else (0.34, 0.34, 0.60)
        r = max(abs(x - cx) / hw, h / top)
    puff = 0
    for (pu, pv, pr, pa) in rnd:
        puff += pa * math.exp(-((s - pu) ** 2 + (t - pv) ** 2) / pr ** 2)
    return max(0.0, min(1.0, (1 - r) * 2.6 + (puff - 0.30) * 0.9))


def frames(name, w, h, k):
    rnd = random.Random(zlib.crc32(f'{name}{k}'.encode()))
    puffs = [(rnd.random(), rnd.random(), 0.08 + 0.12 * rnd.random(), 0.25 + 0.35 * rnd.random()) for _ in range(14)]
    jit = random.Random(k * 7919 + len(name))
    img = []
    for v in range(h):
        row = []
        for u in range(w):
            d = density(name, (u + 0.5) / w, (v + 0.5) / h, puffs)
            thr = (BAYER[(v + k) % 4][(u + 2 * k) % 4] + jit.random() * 4) / 20.0
            if d > thr and d > 0.04:
                row.append(144 if d > 0.6 else 145 if d > 0.3 else 146)
            else:
                row.append(255)
        img.append(row)
    return img


def scaled(p, k, cen=CEN):
    return tuple(round(cen[j] + (p[j] - cen[j]) * k) for j in range(3))


# style 'smoke' (F22_7, Kuoyi 2026-11-30: "use the missile smoke"): the AIM-120 smoke-trail texture of _AMRAM.PIC
# (u 0..61, v 3..127: dense at v 127 = the motor, breaking up into dots at v 3) on two crossed tapered quads per
# side (like AMRAM.SH's own trail), from a thin tip at the LEX / wing-root junction widening and rising aft.
# Frames: texture, mirrored, texture (op 40 flicker).  The small trail (G_LO) is the full one shortened about the tip.
SMOKE_SRC = (0, 3, 62, 125)                   # u, v, w, h in _AMRAM.PIC
SMOKE_TEX = (31, 63)                          # every 2nd texel, so it fits in _F22.PIC
TIP = (14, 4, 38)                             # x, up, fwd: start of the trail (right side)
END = (22, 8, -34)                            # centre of the far end
SMOKE = {                                     # corners: far u0, far u1, near u1, near u0 (v0 = far end)
    'SH': [(END[0] - 12, END[1], END[2]), (END[0] + 12, END[1], END[2]), (TIP[0] + 1.5, TIP[1], TIP[2]),
           (TIP[0] - 1.5, TIP[1], TIP[2])],
    'SV': [(END[0], END[1] + 12, END[2]), (END[0], END[1] - 5, END[2]), (TIP[0], TIP[1] - 1, TIP[2]),
           (TIP[0], TIP[1] + 1.5, TIP[2])],
}


def smoke_texture(pb, P, spot):
    a = open(os.path.join(HERE, '..', '..', '..', 'PIC', '_AMRAM.PIC'), 'rb').read()
    aw, ah, rows = read_pic(a)
    su, sv, sw, sh = SMOKE_SRC; w, h = SMOKE_TEX
    for v in range(h):
        for u in range(w):
            put(pb, P, spot[0] + u, spot[1] + v, a[rows[ah - 1 - (sv + min(sh - 1, v * 2))] + su + u * 2])


def quad_normal(Q):
    import numpy as np
    Q = np.array([(p[0], p[1], p[2]) for p in Q], float); n = np.zeros(3)
    for i in range(4): n += np.cross(Q[i], Q[(i + 1) % 4])
    return tuple(n / np.linalg.norm(n))


def add_vapor(d, pb, log=print, style='cloud'):
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    va = code['va']
    # 1. textures
    P = read_pic(pb); UV = {}
    if style == 'smoke':
        names = list(SMOKE)
        spots = free_areas(c, pb, [SMOKE_TEX]); smoke_texture(pb, P, spots[0])
        (u0, v0), (w, h) = spots[0], SMOKE_TEX
        q = [(u0, v0), (u0 + w - 1, v0), (u0 + w - 1, v0 + h - 1), (u0, v0 + h - 1)]
        for n in names:
            UV[n, 0] = UV[n, 2] = q; UV[n, 1] = [q[1], q[0], q[3], q[2]]
    names = list(SMOKE) if style == 'smoke' else list(SHEETS)
    sizes = [] if style == 'smoke' else [SHEETS[n][1] for n in names for _ in range(3)]
    spots = spots if style == 'smoke' else free_areas(c, pb, sizes)
    for i, n in (() if style == 'smoke' else enumerate(names)):
        w, h = SHEETS[n][1]
        for k in range(3):
            u0, v0 = spots[3 * i + k]; img = frames(n, w, h, k)
            for v in range(h):
                for u in range(w): put(pb, P, u0 + u, v0 + v, img[v][u])
            UV[n, k] = [(u0, v0), (u0 + w - 1, v0), (u0 + w - 1, v0 + h - 1), (u0, v0 + h - 1)]
    # 2. geometry: two clouds (small, full), each = 82 buffer + node x=0 + left/right sheets
    tail = c.find(SIG)
    o, n0, _, e = main_lod(c)[0]
    root = e
    while c[root] == 0xF6: root += 7
    assert c[root] == 0x12 and c[root + 1] == 0 and c[root + 4] == 0x38, 'main root is not the f18_stores hook'
    T = root + 4 + struct.unpack_from('<h', c, root + 2)[0]
    assert c[T] == 0x6C and c[T + 1] == 0
    # T's branches lie > 32 KB from the new block, so the root call goes through STUB, an F0 trampoline in the dead
    # bytes of the old right main-gear billboard part (0x30AC: its own trampoline, then stock bytes up to 0x3117)
    assert c[OLD_R:OLD_R + 3] == b'\xf0\x00\x68' and c[OLD_R + 12] == 0xC3
    A = Asm(tail)

    def cloud(tag, k):
        V = []
        sides = {}
        for sgn, side in ((1, 'R'), (-1, 'L')):
            S = []
            for n in names:
                pts = [scaled(p, k, TIP) for p in SMOKE[n]] if style == 'smoke' else \
                      [scaled(p, k) for p in SHEETS[n][0]]
                pts = [(sgn * p[0], p[1], p[2]) for p in pts]
                b = len(V); V.extend(pts)
                q = list(range(b, b + 4)); uvi = [0, 1, 2, 3]
                nrm = [0, 0, 0]
                if style == 'smoke': nrm = list(quad_normal(pts))
                else: nrm[{'H': 1, 'L': 0}.get(n, 2)] = 1
                fl = []
                for out in (tuple(nrm), tuple(-x for x in nrm)):
                    idx, ui = q[:], uvi[:]
                    if not facing([V[i] for i in idx], out): idx.reverse(); ui.reverse()
                    fl.append([face_tex([V[i] for i in idx], [SLOT + i for i in idx], [UV[n, f][j] for j in ui])
                               for f in range(3)])
                S.append(fl)
            sides[side] = S
        A.label(tag)
        A.b(struct.pack('<BBHH', 0x82, 0, len(V), SLOT * 8) + b''.join(struct.pack('<hhh', x, f, u) for x, u, f in V))
        NODE(A, tag + 'N', (16384, 0, 0), (0, 0, 0), tag + 'L', tag + 'R')    # eye x >= 0: left (far), then right
        for side in 'LR':
            A.label(tag + side)
            for i, fl in enumerate(sides[side]):
                for w, fb in enumerate(fl):
                    t = f'{tag}{side}{i}{w}'
                    A.label(t)
                    A.f(10, lambda L, t=t: b'\x40\x00\x03\x00' + b''.join(
                        struct.pack('<h', L[f'{t}F{f}'] - (L[t] + 4 + 2 * f)) for f in range(3)))
                    for f in range(3):
                        A.label(f'{t}F{f}'); A.b(fb[f])
                        if f < 2:
                            A.label(f'{t}J{f}')
                            A.f(4, lambda L, t=t, f=f: b'\x48\x00' + struct.pack('<h', L[f'{t}E'] - (L[f'{t}J{f}'] + 4)))
                    A.label(f'{t}E')
            A.b(b'\x1e')
        return V

    # V (called by the root hook through STUB): eye above the wing plane -> aircraft (jump to the old chain top T),
    # then cloud; eye below -> cloud, then aircraft
    A.label('V'); A.f(18, lambda L: struct.pack('<BB6h', 0x06, 0, 0, 0, 16384, -1, 0, 0) +
                      struct.pack('<hh', L['AIRC'] - (L['V'] + 16), L['VAPS'] - (L['V'] + 18)))
    A.b(b'\x00\x00')
    A.label('AIRC'); A.b(bytes(13))                    # F0 trampoline to T, written below
    A.label('SKIP'); A.b(b'\x1e')
    A.label('VAPS'); A.f(0, lambda L: b'')
    cloud('LO', 0.55 if style == 'smoke' else 0.6); cloud('HI', 1.0)
    A.build()
    tk_old = thunk(c)

    def f0(L, tk):
        src = f"""
            pushfd
            pushad
            mov eax, dword ptr [0x51ce26]
            test eax, eax
            jle skip
            movzx ecx, word ptr [0x580bec]
            mov ebx, dword ptr [ecx*4 + 0x553848]
            test ebx, ebx
            je skip
            cmp byte ptr [ebx], 4
            jne skip
            mov eax, dword ptr [ebx + 0x19b]
            cmp eax, {G_HI}
            jge hi
            cmp eax, {G_LO}
            jge lo
        skip:
            popad
            popfd
            push {va + L['SKIP']:#x}
            push {tk:#x}
            ret
        lo:
            popad
            popfd
            push {va + L['LO']:#x}
            push {tk:#x}
            ret
        hi:
            popad
            popfd
            push {va + L['HI']:#x}
            push {tk:#x}
            ret
        """
        return b'\xf0\x00' + ks_asm(src, va + L['VAPS'] + 2)
    j = A.items.index(('L', 'VAPS')) + 1
    k = 0
    for _ in range(6):
        A.items[j] = ('F', k, lambda L, k=k: f0(L, 0x7FFFFFF0)[:k] if k else b'')
        A.build(); b = f0(A.lab, 0x7FFFFFF0)
        if len(b) == k: break
        k = len(b)
    A.items[j] = ('B', bytes(k))
    blk = bytearray(A.build())
    L = len(blk); tk = tk_old + L
    b = f0(A.lab, tk); assert len(b) == k
    p0 = A.lab['VAPS'] - tail; blk[p0:p0 + k] = b
    relocs = []
    for v in (tk, va + A.lab['SKIP'], va + A.lab['LO'], va + A.lab['HI']):
        q = 0
        while True:
            q = b.find(struct.pack('<I', v), q)
            if q < 0: break
            relocs.append(p0 + q); q += 4
    assert len(relocs) == 6, relocs
    def tramp(buf, pos, tgt):
        buf[pos:pos + 13] = b'\xf0\x00\x68' + struct.pack('<I', va + tgt) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    p1 = A.lab['AIRC'] - tail; tramp(blk, p1, T); relocs += [p1 + 3, p1 + 8]
    tramp(c, STUB, A.lab['V']); relocs += [STUB + 3 - tail, STUB + 8 - tail]
    struct.pack_into('<h', c, root + 2, STUB - (root + 4))
    log(f'vapor ({style}): {L} bytes, textures at {spots}')
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)


# ---------------------------------------------------------------------------------------------------------------
# F22_7 (Kuoyi 2026-11-30: "back to F22_4, use the missile smoke"): no SH-drawn cloud.  While the F-22 is drawn and
# pulls G, its F0 spawns FA's own smoke puffs (smoke.SH effects, the white type 9 that missile / burning trails use)
# at both wing-root leading edges.  A puff stays where it was made and grows from R0 to R1 over its short life, so
# the stream is thin at the root and widens behind the aircraft.  FA.EXE calls (absolute, the EXE is not relocated):
#   0x4d5e58(&m, a, b, c)  stdcall: matrix from the object's angles words +0x1D/+0x1F/+0x21 (as FA 0x4A0200)
#   0x4d64d8(&v, &m)       stdcall: rotate dword vector v (x, up, fwd; SH units << 8, like the CE wingtip points)
#   0x443e80(-1, type, &pos, life s, r0, r1, owner) stdcall: FA's smoke-puff spawner (as the smoke emitters 0x4430A6)
# then the puff's end time +0x44 = start +0x40 + PUFF_LIFE (1/256 s), shorter than the 1 s minimum of `life`.
ROOT = (14, 4, 36)                  # right wing-root leading edge (x, up, fwd)
PUFF_TYPE = 9                       # smoke.SH: 7 dark, 8 grey, 9 white
PUFF_LIFE = 0x60                    # 0.375 s
R0, R1_LO, R1_HI = 3, 18, 36        # puff radius at birth / at death (small G_LO, big G_HI)
MARGIN, S_MIN = 30, 512             # puff at least 30 units nearer than the aircraft centre; pull factor >= 1/2
# Draw order (found after F22_8/9 still hid the smoke seen from straight behind): FA's draw list 0x4D057C sorts by
# key = rough distance (max + mid/4 + min/4 of |d|) + CODE word +2 << 8, far first.  That word is a push-back:
# 0 on every aircraft, 330 on SMOKE.SH, 1000s on runways / ships.  So a puff counts 330 units farther than it is
# and anything near it is drawn over it.  F22_10/11: give the F-22 a push-back of SORT_BIAS (> 330 + root offset)
# and no eye-ray pull.  Cost: an aircraft / missile less than ~SORT_BIAS units behind the F-22 is drawn over it.
SORT_BIAS = 384
NO_PULL = dict(margin=-30000, bias=SORT_BIAS)
# F22_12/13 (Kuoyi on F22_10: from below the smoke shows through the belly): the F0 rewrites CODE+2 itself every
# draw: SORT_BIAS while puffing and the eye is above the wing (eye up word 0x51CDAC >= EYE_UP), else 0.  The sort
# for the next frame uses it (one frame late); all F-22s share the word (last one drawn wins).
EYE_UP = 0
DYN = dict(margin=-30000, dyn_bias=SORT_BIAS)
# F22_14/15 (Kuoyi on F22_12/13: the smoke should fan out sideways, wider with more G, like his photos): each puff
# gets a sideways (and a little upward) velocity in the aircraft frame, rotated to the world: angle from the trail
# axis = atan((G - 3.5) * 0.06), about 3 deg at 4.5 G, 10 deg at 6.5 G, 18 deg at 9 G (capped at 24 deg).
SPREAD_G0, SPREAD_KMAX, SPREAD_DIV, SPREAD_UP = 896, 1900, 4267, 77
SPREADING = dict(DYN, spread=True)
MAIN_ONLY = dict(SPREADING, main_only=True)   # F22_16/17
# F22_9 (Kuoyi: the fainter clear smoke of a Sidewinder launch): AIM9M.JT PROJ smoke = type 10, life 2, r 5 -> 30
SIDEWINDER = dict(ptype=10, r0=5, r1=(18, 30))
# smoke_src keywords of the F22 default 'clear5' (= MAIN_ONLY + SIDEWINDER), for ww2auto SMOKE (YF-23)
MAIN_ONLY_KW = dict(MAIN_ONLY)
SIDEWINDER_KW = dict(ptype=10, r0=5, r1_lo=18, r1_hi=30)
# smoke-type demo (Kuoyi: show every FA smoke): types 7..11 side by side across the span, left to right
DEMO = dict(demo=[(t, (x, 4, 0)) for t, x in zip((7, 8, 9, 10, 11), (-60, -30, 0, 30, 60))], r0=4, r1=(30, 30))


def smoke_src(tail_asm, code2, data, demo=None, margin=None, dyn_bias=None, spread=False, main_only=False,
              ptype=PUFF_TYPE, r0=R0, r1_lo=R1_LO, r1_hi=R1_HI, life=PUFF_LIFE, root=ROOT):
    """x86 source (no F0 prefix) of the high-G smoke-puff spawner.  tail_asm = the lines that resume the bytecode
    (push target; push do_start_interp; ret), code2 = VA of CODE+2 (dyn_bias), data = VA of the DATA dword (main_only).
    Shared by add_smoke (F-22) and ww2auto SMOKE (YF-23, Kuoyi 2026-12-22)."""
    DATA = [data]
    def main_view_check():
        # only the main 3D view sets the sort word: FA also draws the F-22 in the small OTHER VIEW / TARGET CAM
        # panels, and the last view drawn would otherwise decide the main view's order (Kuoyi on F22_14).  A panel has a
        # much smaller projection scale (dword 0x518308) than the main view; DATA keeps the largest one seen.
        return f'''mov eax, dword ptr [0x518308]
            cmp eax, dword ptr [{DATA[0]:#x}]
            jle mv0
            mov dword ptr [{DATA[0]:#x}], eax
        mv0:
            mov edx, dword ptr [{DATA[0]:#x}]
            shr edx, 1
            cmp eax, edx
            jl out'''

    def spread_lat():
        # edi = sideways puff speed = aircraft speed (obj+0x34, ft/s << 8 = world units/s << 8) x tan(angle),
        # tan = clamp(G*256 - SPREAD_G0, 0, SPREAD_KMAX) / SPREAD_DIV
        return f'''
            mov eax, dword ptr [ebx + 0x19b]
            sub eax, {SPREAD_G0}
            jge sp0
            xor eax, eax
        sp0:
            cmp eax, {SPREAD_KMAX}
            jle sp1
            mov eax, {SPREAD_KMAX}
        sp1:
            imul dword ptr [ebx + 0x34]
            mov ecx, {SPREAD_DIV}
            idiv ecx
            mov edi, eax
'''

    def spread_rot(rx):
        # velocity (out = sign(x) * edi, up = edi * SPREAD_UP / 256, fwd 0) rotated like the position; matrix at [esp]
        sg = 'neg eax' if rx < 0 else ('xor eax, eax' if rx == 0 else '')
        return f'''
            mov eax, edi
            {sg}
            mov dword ptr [esp + 0x80], eax
            mov eax, edi
            imul eax, {SPREAD_UP}
            sar eax, 8
            mov dword ptr [esp + 0x84], eax
            mov dword ptr [esp + 0x88], 0
            lea eax, [esp]
            push eax
            lea eax, [esp + 0x84]
            push eax
            mov eax, 0x4d64d8
            call eax
'''

    def spread_set():
        # puff velocity dwords +0x22/+0x26/+0x2A (world units/s << 8; FA eases them to the wind target +0x2E..)
        return '''
            mov ecx, dword ptr [esp + 0x80]
            mov dword ptr [eax + 0x22], ecx
            mov ecx, dword ptr [esp + 0x84]
            mov dword ptr [eax + 0x26], ecx
            mov ecx, dword ptr [esp + 0x88]
            mov dword ptr [eax + 0x2a], ecx
'''

    def side(sx, n, pt=None, pos=None):
        # painter fix (F22_8, Kuoyi: the smoke over the spine was hidden by the spine): FA sorts objects by distance,
        # and a puff born at the root lies beyond the aircraft centre when seen from behind, so the aircraft is drawn
        # over it.  Slide the puff along the eye ray (same spot on screen) to at most MARGIN units nearer than the
        # aircraft centre, and shrink its radii by the same factor so it looks the same size.  Eye = words
        # 0x51CDAA/AC/AE (x, up, fwd) in model units while the object is drawn.
        rx, ru, rf = pos or (sx, root[1], root[2])
        pt = ptype if pt is None else pt
        return f"""
            movsx eax, word ptr [0x51cdaa]
            mov dword ptr [esp + 0x50], eax
            movsx eax, word ptr [0x51cdac]
            mov dword ptr [esp + 0x54], eax
            movsx eax, word ptr [0x51cdae]
            mov dword ptr [esp + 0x58], eax
            mov eax, {rx}
            sub eax, dword ptr [esp + 0x50]
            mov dword ptr [esp + 0x5c], eax
            mov eax, {ru}
            sub eax, dword ptr [esp + 0x54]
            mov dword ptr [esp + 0x60], eax
            mov eax, {rf}
            sub eax, dword ptr [esp + 0x58]
            mov dword ptr [esp + 0x64], eax
            fild dword ptr [esp + 0x5c]
            fmul st(0), st(0)
            fild dword ptr [esp + 0x60]
            fmul st(0), st(0)
            faddp st(1), st(0)
            fild dword ptr [esp + 0x64]
            fmul st(0), st(0)
            faddp st(1), st(0)
            fsqrt
            fild dword ptr [esp + 0x50]
            fmul st(0), st(0)
            fild dword ptr [esp + 0x54]
            fmul st(0), st(0)
            faddp st(1), st(0)
            fild dword ptr [esp + 0x58]
            fmul st(0), st(0)
            faddp st(1), st(0)
            fsqrt
            mov dword ptr [esp + 0x68], {MARGIN if margin is None else margin}
            fisub dword ptr [esp + 0x68]
            fdiv st(0), st(1)
            mov dword ptr [esp + 0x68], 1024
            fimul dword ptr [esp + 0x68]
            fistp dword ptr [esp + 0x6c]
            fstp st(0)
            mov eax, dword ptr [esp + 0x6c]
            cmp eax, 1024
            jle sa{n}
            mov eax, 1024
        sa{n}:
            cmp eax, {S_MIN}
            jge sb{n}
            mov eax, {S_MIN}
        sb{n}:
            mov ecx, dword ptr [esp + 0x5c]
            imul ecx, eax
            sar ecx, 10
            add ecx, dword ptr [esp + 0x50]
            shl ecx, 8
            mov dword ptr [esp + 0x40], ecx
            mov ecx, dword ptr [esp + 0x60]
            imul ecx, eax
            sar ecx, 10
            add ecx, dword ptr [esp + 0x54]
            shl ecx, 8
            mov dword ptr [esp + 0x44], ecx
            mov ecx, dword ptr [esp + 0x64]
            imul ecx, eax
            sar ecx, 10
            add ecx, dword ptr [esp + 0x58]
            shl ecx, 8
            mov dword ptr [esp + 0x48], ecx
            mov ecx, esi
            imul ecx, eax
            sar ecx, 10
            inc ecx
            mov dword ptr [esp + 0x70], ecx
            mov ecx, {r0}
            imul ecx, eax
            sar ecx, 10
            inc ecx
            mov dword ptr [esp + 0x74], ecx
            movsx eax, word ptr [ebx + 0x21]
            push eax
            movsx eax, word ptr [ebx + 0x1f]
            push eax
            movsx eax, word ptr [ebx + 0x1d]
            push eax
            lea eax, [esp + 0x0c]
            push eax
            mov eax, 0x4d5e58
            call eax
            lea eax, [esp]
            push eax
            lea eax, [esp + 0x44]
            push eax
            mov eax, 0x4d64d8
            call eax
            mov eax, dword ptr [ebx + 0x11]
            add dword ptr [esp + 0x40], eax
            mov eax, dword ptr [ebx + 0x15]
            add dword ptr [esp + 0x44], eax
            mov eax, dword ptr [ebx + 0x19]
            add dword ptr [esp + 0x48], eax
{spread_rot(rx) if spread else ''}            push 0
            push dword ptr [esp + 0x74]
            push dword ptr [esp + 0x7c]
            push 1
            lea eax, [esp + 0x50]
            push eax
            push {pt}
            push -1
            mov eax, 0x443e80
            call eax
            test eax, eax
            je nopuff{n}
            mov ecx, dword ptr [eax + 0x40]
            add ecx, {life}
            mov dword ptr [eax + 0x44], ecx
{spread_set() if spread else ''}        nopuff{n}:
        """

    return f"""
            pushfd
            pushad
            mov eax, dword ptr [0x51ce26]
            test eax, eax
            jle done
            movzx ecx, word ptr [0x580bec]
            mov ebx, dword ptr [ecx*4 + 0x553848]
            test ebx, ebx
            je done
            cmp byte ptr [ebx], 4
            jne done
            mov eax, dword ptr [ebx + 0x19b]
            mov esi, {r1_hi}
            cmp eax, {G_HI}
            jge go
            mov esi, {r1_lo}
            cmp eax, {G_LO}
            jl done
        go:
{spread_lat() if spread else ''}            sub esp, 0xa0
            {''.join(side(0, i, t, q) for i, (t, q) in enumerate(demo)) if demo else side(root[0], 0) + side(-root[0], 1)}
            add esp, 0xa0
            {f'''movsx eax, word ptr [0x51cdac]
            xor ecx, ecx
            cmp eax, {EYE_UP}
            jl setb
            mov ecx, {dyn_bias}
            jmp setb
        done:
            xor ecx, ecx
        setb:
            {main_view_check() if main_only else ''}
            mov word ptr [{code2:#x}], cx
        out:''' if dyn_bias else 'done:'}
            popad
            popfd
{tail_asm}
        """


def add_smoke(d, log=print, demo=None, margin=None, bias=None, dyn_bias=None, spread=False, main_only=False, ptype=PUFF_TYPE, r0=R0, r1=(None, None), life=PUFF_LIFE):
    r1_lo, r1_hi = r1[0] or R1_LO, r1[1] or R1_HI
    d = bytearray(d)
    pe, secs, code, c = code_of(d)
    va = code['va']
    tail = c.find(SIG)
    o, n0, _, e = main_lod(c)[0]
    root = e
    while c[root] == 0xF6: root += 7
    assert c[root] == 0x12 and c[root + 1] == 0 and c[root + 4] == 0x38, 'main root is not the f18_stores hook'
    T = root + 4 + struct.unpack_from('<h', c, root + 2)[0]
    assert c[T] == 0x6C and c[T + 1] == 0
    assert c[OLD_R:OLD_R + 3] == b'\xf0\x00\x68' and c[OLD_R + 12] == 0xC3

    def f0(at, tk):
        src = smoke_src(f"""            push {va + T:#x}
            push {tk:#x}
            ret""", va + 2, DATA[0], demo=demo, margin=margin, dyn_bias=dyn_bias, spread=spread, main_only=main_only,
                        ptype=ptype, r0=r0, r1_lo=r1_lo, r1_hi=r1_hi, life=life)
        b = b'\xf0\x00' + ks_asm(src, at)
        return b + bytes(4) if main_only else b   # + DATA dword (largest projection scale seen)
    tk_old = thunk(c)
    DATA = [0x7FFFFF00]
    k = len(f0(va + tail + 2, 0x7FFFFFF0))
    tk = tk_old + k
    DATA[0] = va + tail + k - 4
    blk = f0(va + tail + 2, tk); assert len(blk) == k
    relocs = []
    for v in (va + T, tk):
        q = blk.find(struct.pack('<I', v)); assert q > 0 and blk.find(struct.pack('<I', v), q + 1) < 0
        relocs.append(q)
    if dyn_bias:                             # the `mov word ptr [CODE+2], cx` address
        q = blk.find(struct.pack('<I', va + 2)); assert q > 0; relocs.append(q)   # one write since F22_16
        assert blk.find(struct.pack('<I', va + 2), q + 1) < 0         # (F22_12..15: two, see git history)
    if main_only:                            # the 3 DATA references
        q = -1
        for _ in range(3):
            q = blk.find(struct.pack('<I', DATA[0]), q + 1); assert 0 < q < k - 4; relocs.append(q)
        assert blk.find(struct.pack('<I', DATA[0]), q + 1) in (-1,)
    c[STUB:STUB + 13] = b'\xf0\x00\x68' + struct.pack('<I', va + tail) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    relocs += [STUB + 3 - tail, STUB + 8 - tail]
    struct.pack_into('<h', c, root + 2, STUB - (root + 4))
    if bias is not None:                     # CODE+2 = FA draw-sort push-back (see SORT_BIAS)
        assert struct.unpack_from('<h', c, 2)[0] == 0; struct.pack_into('<h', c, 2, bias)
    log(f'smoke (bias {bias}, margin {margin}): {k}-byte F0, puffs type {ptype} r {r0}->{r1_lo}/{r1_hi}, life {life}/256 s, eye-ray margin {MARGIN}')
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
