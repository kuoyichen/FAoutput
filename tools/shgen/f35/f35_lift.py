#!/usr/bin/env python3
"""F-35B lift fan door, turning fan and auxiliary inlet doors (Kuoyi 2026-12-07: "a big door behind the cockpit
that opens to 45 deg, inside a turning lift-fan propeller texture (the A-10 engine texture can be used), a small
door behind the lift fan ... bay-door style").

One boxed object for f35_order, called from the painter tree:

    F0 x86 (|_PLvtAngle|):  0 -> CLOSED, else OPEN
    OPEN:   82 cavity + walls / floor faces (dark) ; C4 fan (heading spun by the clock) -> fan disc ;
    CLOSED: 82 + the doors' outer faces in the model frame (F35B_5: static, no C4 = no 1-unit gap) ; 00 00

The door is the spine panels behind the canopy (fwd 45 .. 20, their own faces and UVs, plus a grey inner side);
it lifts its front edge by min(3 x VEC, 45 deg) (fully open from VEC 15).  The two aux doors are the spine quads
fwd 20 .. 9 (x -3..1 and 1..5), hinged on their outer edges, opening up by min(4 x VEC, 60 deg) like bay doors.
The fan is a 12-gon (radius 4.5) on the cavity floor, textured with the A-10 engine fan (_A10.PIC u 156..198,
v 65..99) resampled to a 32 x 32 circle in a free area of the F-35B PIC.
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..')):
    if p not in sys.path: sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f35_imports import thunks
from f18g_growler import SIG

SLOT = 540
# tree faces (x, fwd, up) that become the door / the aux doors
# F35B_3 (Kuoyi on F35B_2: "move the big door forward by about half the distance from the fan's trailing edge to
# the hinge; widen it by the sloped fuselage on each side, about half the door width each; inner side white; fan
# 1.5 x"): the door = the spine top AND the two side slopes (x -9 .. 10) from the canopy rim (fwd 45) back to the
# new hinge line fwd 25 (was 20); the four spine quads fwd 28 .. 20 are cut at fwd 25 (door piece / fixed piece)
DOOR_P = [{(-5, 45, 3), (1, 28, 5), (-3, 28, 4)}, {(-5, 45, 3), (3, 44, 6), (1, 28, 5)}, {(3, 44, 6), (5, 28, 4), (1, 28, 5)},
          {(3, 44, 6), (6, 45, 3), (5, 28, 4)},
          {(-5, 45, 3), (-3, 28, 4), (-8, 28, 0)}, {(-9, 45, 1), (-5, 45, 3), (-8, 28, 0)},        # left slope
          {(6, 45, 3), (10, 45, 0), (5, 28, 4)}, {(10, 45, 0), (10, 28, 0), (5, 28, 4)}]           # right slope
SPLIT_P = [{(-8, 28, 0), (-3, 28, 4), (-3, 20, 4), (-8, 20, 0)}, {(-3, 28, 4), (1, 28, 5), (1, 20, 5), (-3, 20, 4)},
           {(1, 28, 5), (5, 28, 4), (5, 20, 4), (1, 20, 5)}, {(5, 28, 4), (10, 28, 0), (10, 20, 0), (5, 20, 4)}]
CUT_F, CUT_F0, CUT_F1 = 25, 28, 20               # the quads run fwd 28 .. 20; the door keeps 28 .. 25
AUX_P = {'L': {(-3, 20, 4), (1, 20, 5), (1, 9, 4), (-3, 9, 3)}, 'R': {(1, 20, 5), (5, 20, 4), (4, 9, 3), (1, 9, 4)}}
OUTLINE = [(-9, 45, 1), (-5, 45, 3), (3, 44, 6), (6, 45, 3), (10, 45, 0), (10, 25, 0), (5, 25, 4), (1, 25, 5),
           (-3, 25, 4), (-8, 25, 0), (-8, 28, 0)]
FLOOR_P = [(-9, 45), (10, 45), (10, 25), (-8, 25)]   # convex floor under OUTLINE
AUX_OUT = [(-3, 20, 4), (1, 20, 5), (5, 20, 4), (4, 9, 3), (1, 9, 4), (-3, 9, 3)]
FLOOR_UP, AUX_FLOOR_UP = -2, 0
HINGE = (1, 25, 5)                           # door pivot (x, fwd, up): top of the rear edge
AUX_HINGE = {'L': (-3, 15, 3), 'R': (5, 15, 3)}
FAN_C, FAN_R, FAN_N = (1, 35, -2), 6.75, 12  # F35B_3: radius 4.5 -> 6.75 (1.5 x), on the floor (drawn after it)
DOOR_MAX, AUX_MAX = 45, 60                   # deg
DOOR_K, AUX_K = 3, 4                         # x VEC
FWD_SPLIT = 22                               # F35B_3: plane between the aux doors (fwd <= 20) and the big door (>= 25)
# F35B_3b (Kuoyi: "no white on the door's inside"; "grey part-circles over the turning fan"): lit (0x20) flat faces
# are shaded along the grey ramp, so the white inner side drew mid grey -> unlit 0x641; FA's face reader keeps the
# corner indices at 0x51D034 and the UVs from 0x51D052 = room for 15 corners: the 16-gon fan overwrote its own UVs
# -> back to 12 corners
DOORIN_FL = 0x641
FAN_REV_S = 1.5                              # turns per second
WALL, FLOOR, DOORIN, AUXIN = 157, 159, 144, 151   # F35B_3: big door inner side white (144, lit grey ramp top)
FAN_SRC = (156, 65, 198, 99)                 # _A10.PIC fan: u0, v0, u1, v1 (inclusive)
AT = {}
BOX_FMAX = float(os.environ.get('F35_LIFTF', 43))
DOOR_BOX_UP = float(os.environ.get('F35_LIFTDU', 5.5))        # F35B_3: doors' box bottom (spine top up 5)
CAV_BOX = ((-4, 12, -2.5), (6, 42, -1.5))      # F35B_3: cavity's box, inside the body (wider boxes reorder the tree worse)


# ------------------------------------------------------------------ faces
def _nrm(P):
    Q = np.array(P, float); n = np.zeros(3)
    for k in range(len(Q)): n += np.cross(Q[k], Q[(k + 1) % len(Q)])
    return n


def oriented(P, outward):
    """P (x, fwd, up) wound so FA's sum P x P points inward (= against outward)"""
    return list(P) if np.dot(_nrm(P), outward) < 0 else list(P)[::-1]


def unit(v):
    v = np.array(v, float); return v / (np.linalg.norm(v) or 1)


class Part:
    def __init__(s, slot, pivot=(0, 0, 0)): s.slot, s.piv, s.pts, s.faces = slot, pivot, [], []
    def add(s, P, col, fl, out, uv=None):
        P = oriented([tuple(int(round(t)) for t in q) for q in P], out)
        if uv is not None: uv = [uv[tuple(int(round(t)) for t in q)] for q in P]
        for q in P:
            if q not in s.pts: s.pts.append(q)
        s.faces.append((P, col, fl, unit(out), uv))
    def raw(s, F, flip=False, col=None, fl=0x661):
        """a tree face as is (its flags, colour, normal, UVs) or its back side in flat colour col"""
        P = [tuple(q) for q in F['P']]
        n = np.array([F['nrm'][0], F['nrm'][2], F['nrm'][1]], float)         # (x, up, fwd) -> (x, fwd, up)
        if not flip:
            for q in P:
                if q not in s.pts: s.pts.append(q)
            s.faces.append((P, F['col'], F['fl'], unit(n), list(F['uv']) if F.get('uv') else None, F['nrm']))
        else:
            s.add(P, col, fl, -n)
    def bytes(s, hdr=b'', split=None):
        """split = k: (load + first k faces, the other faces) instead of one string"""
        piv = s.piv
        loc = lambda q: (q[0] - piv[0], q[1] - piv[1], q[2] - piv[2])
        b = bytearray(hdr) + struct.pack('<BBHH', 0x82, 0, len(s.pts), s.slot * 8)
        b += b''.join(struct.pack('<hhh', *loc(q)) for q in s.pts)
        cut = None
        for fi, f in enumerate(s.faces):
            if fi == split: cut = len(b)
            P, col, fl, n, uv = f[:5]
            nn = f[5] if len(f) > 5 else [max(-32767, min(32767, int(round(32767 * t)))) for t in (n[0], n[2], n[1])]
            if len(f) <= 5: fl |= 0x400
            px, pf, pu = loc(P[0])
            b += b'\xFC' + struct.pack('<HH', fl, col) + struct.pack('<hhh', *nn) + struct.pack('<bbb', px, pu, pf)
            if fl & 0x400: b += bytes([len(P)]) + b''.join(struct.pack('<H', s.slot + s.pts.index(q)) for q in P)
            else: b += bytes([len(P)]) + bytes(s.slot + s.pts.index(q) for q in P)
            if fl & 4:
                if fl & 0x100: b += b''.join(struct.pack('<BB', *t) for t in uv)
                else: b += b''.join(struct.pack('<HH', *t) for t in uv)
        if split is not None: return bytes(b[:cut]), bytes(b[cut:])
        return bytes(b)


# ------------------------------------------------------------------ plan
def _key(F): return frozenset(tuple(q) for q in F['P'])


def plan(faces):
    want = {frozenset(p): 'D' for p in DOOR_P}
    want.update({frozenset(p): 'S' for p in SPLIT_P})
    want.update({frozenset(p): k for k, p in AUX_P.items()})
    got = {}
    for F in faces:
        k = _key(F)
        if k in want: got.setdefault(want[k], []).append(F)
    assert len(got.get('D', [])) == len(DOOR_P) and len(got.get('S', [])) == len(SPLIT_P) and \
        len(got.get('L', [])) == 1 and len(got.get('R', [])) == 1, {k: len(v) for k, v in got.items()}
    got['cut'] = {(F['o'], _key(F)): split(F) for F in got['S']}
    return got


def split(F):
    """a spine quad fwd CUT_F0 .. CUT_F1 cut at fwd CUT_F: (door piece CUT_F0 .. CUT_F, fixed piece CUT_F .. CUT_F1).
    The cut corners take the slot of the fwd-CUT_F1 corner of the same x (the tree gives them their own slot with
    that corner's F6 shading record: the section is the same along the quad)."""
    t = (CUT_F0 - CUT_F) / (CUT_F0 - CUT_F1)
    P = [tuple(q) for q in F['P']]; uv = list(F['uv']) if F.get('uv') else None
    far = {q[0]: i for i, q in enumerate(P) if q[1] == CUT_F1}
    near = {q[0]: i for i, q in enumerate(P) if q[1] == CUT_F0}
    def cut(i):                                   # corner i -> its point on the cut line (+ uv, slot)
        x = P[i][0]; a, b = near[x], far[x]
        p = tuple(int(round(P[a][m] + (P[b][m] - P[a][m]) * t)) for m in range(3))
        u = tuple(int(round(uv[a][m] + (uv[b][m] - uv[a][m]) * t)) for m in range(2)) if uv else None
        return p, u, F['idx'][b]
    door = dict(F); fixed = dict(F)
    dP, dU, dI, fP, fU, fI = [], [], [], [], [], []
    for i, q in enumerate(P):
        p, u, s = cut(i)
        if q[1] == CUT_F0:
            dP.append(q); dU.append(uv[i] if uv else None); dI.append(F['idx'][i])
            fP.append(p); fU.append(u); fI.append(s)
        else:
            dP.append(p); dU.append(u); dI.append(F['idx'][i])
            fP.append(q); fU.append(uv[i] if uv else None); fI.append(F['idx'][i])
    door.update(P=dP, uv=dU if uv else None, idx=dI)
    fixed.update(P=fP, uv=fU if uv else None, idx=fI)
    return door, fixed


def hook(got):
    drop = {(F['o'], _key(F)) for k in 'DLR' for F in got[k]}
    cut = got['cut']
    def h(F):
        if F is None: return None
        k = (F['o'], _key(F))
        if k in cut: return cut[k][1]
        return [] if k in drop else F
    return h


# ------------------------------------------------------------------ texture
def fan_texture(pb, a10, at):
    """resample the A-10 fan ellipse to a 32 x 32 circle at `at` (u, v) of pb; outside the circle = floor black"""
    import f35a
    S = f35a.pic_rows(bytearray(a10)); T = f35a.pic_rows(pb)
    u0, v0, u1, v1 = FAN_SRC; cu, cv = (u0 + u1) / 2, (v0 + v1) / 2; ru, rv = (u1 - u0 + 1) / 2, (v1 - v0 + 1) / 2
    for j in range(32):
        for i in range(32):
            x, y = (i + 0.5 - 16) / 16, (j + 0.5 - 16) / 16
            if x * x + y * y > 1: T[at[1] + j, at[0] + i] = FLOOR; continue
            k = S[int(cv + y * rv), int(cu + x * ru)]
            T[at[1] + j, at[0] + i] = FLOOR if k == 255 else k
    f35a.write_pic(pb, T)


# ------------------------------------------------------------------ parts
def parts(got, tex_at):
    cen = np.array([1, 32, 1], float)
    # cavity (top level, model frame): walls under the outline down to the floor, floor, aux well
    # F35B_3: two pits (main, aux well), each its floor FIRST and then its walls (a wall can hide the floor, never
    # the other way round); the fan goes between the main floor and the main walls
    cavs = []
    for ring, fu in ((OUTLINE, FLOOR_UP), (AUX_OUT, AUX_FLOOR_UP)):
        cav = Part(SLOT); cavs.append(cav)
        fl = [(q[0], q[1], fu) for q in (FLOOR_P if ring is OUTLINE else ring)]
        cav.add(fl, FLOOR, 0x661, (0, 0, 1))
        cc = np.mean(np.array(ring, float), 0)
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            if a[2] <= fu and b[2] <= fu: continue
            P = [a, b, (b[0], b[1], fu), (a[0], a[1], fu)]
            m = np.mean(np.array(P, float), 0)
            out = m - np.array([cc[0], cc[1], m[2]])              # seen from inside the well: "outward" = toward the axis
            cav.add(P, WALL, 0x661, -out)
    # fan disc (C4 frame at FAN_C, spun by heading)
    fan = Part(SLOT + 40, FAN_C)                               # own slots: the main walls follow it
    P = []; uv = {}
    for k in range(FAN_N):
        a = 2 * math.pi * (k + 0.5) / FAN_N
        q = (FAN_C[0] + FAN_R * math.cos(a), FAN_C[1] + FAN_R * math.sin(a), FAN_C[2])
        qi = tuple(int(round(t)) for t in q)
        P.append(qi)
        uv[qi] = (tex_at[0] + int(round(16 + 15.5 * (qi[0] - FAN_C[0]) / FAN_R)),
                  tex_at[1] + int(round(16 - 15.5 * (qi[1] - FAN_C[1]) / FAN_R)))
    P = [q for i, q in enumerate(P) if q not in P[:i]]
    fan.add(P, 0, 0x64c, (0, 0, 1), uv)
    # door (C4 frame at HINGE): the spine faces + their inner side
    # F35B_2: open = outer + grey inner side; closed = outer only (the inner side drew through the fuselage)
    door, door0 = Part(SLOT, HINGE), Part(SLOT, HINGE)
    DF = list(got['D']) + [v[0] for v in got['cut'].values()]
    for F in DF: door.raw(F, flip=True, col=DOORIN, fl=DOORIN_FL)            # inner side first: the door is a convex shell
    for F in DF: door.raw(F); door0.raw(F)
    aux, aux0 = {}, {}
    for sd in 'LR':
        p = Part(SLOT, AUX_HINGE[sd]); p.raw(got[sd][0], flip=True, col=AUXIN); p.raw(got[sd][0]); aux[sd] = p
        p = Part(SLOT, AUX_HINGE[sd]); p.raw(got[sd][0]); aux0[sd] = p
    # F35B_5 (Kuoyi: "closed moving parts show gaps against the body"): FA places a C4 part to whole units, so a
    # closed door drawn as a C4 part sits up to 1 unit off the skin around it. Closed = the same outer faces drawn
    # statically in the model frame (no C4): exactly on the skin's own vertices.
    static = Part(SLOT)
    for F in DF: static.raw(F)
    for sd in 'LR': static.raw(got[sd][0])
    return cavs, fan, door, aux, door0, aux0, static


def _rot_x(p, piv, ang):
    f, u = p[1] - piv[1], p[2] - piv[2]; c, s = math.cos(ang), math.sin(ang)
    return (p[0], piv[1] + f * c - u * s, piv[2] + f * s + u * c)


def box():
    pts = [(q[0], q[1], FLOOR_UP) for q in OUTLINE] + list(OUTLINE) + list(AUX_OUT) + [(q[0], q[1], AUX_FLOOR_UP) for q in AUX_OUT]
    for deg in range(0, DOOR_MAX + 1, 5):
        pts += [_rot_x(q, HINGE, math.radians(deg)) for q in OUTLINE]
    for sd, sg in (('L', 1), ('R', -1)):
        h = AUX_HINGE[sd]
        for q in AUX_P[sd]:
            dx = q[0] - h[0]; du = q[2] - h[2]
            for deg in range(0, AUX_MAX + 1, 10):
                a = math.radians(deg) * (1 if dx > 0 else -1)
                pts.append((h[0] + dx * math.cos(a) - du * math.sin(a), q[1], h[2] + dx * math.sin(a) + du * math.cos(a)))
    P = np.array(pts, float)
    return tuple(P.min(0) - 0.5), tuple(P.max(0) + 0.5)


# ------------------------------------------------------------------ block
def _x86(ks, at_va, L, vt_va, tk_va, va):
    mx = int(95 * 65536 / 360)
    dmax, amax = int(DOOR_MAX * 65536 / 360), int(AUX_MAX * 65536 / 360)
    spin = int(round(FAN_REV_S * 256))       # heading += 65536 * rev/s per second; clock = 1/256 s
    src = f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        movsx eax, word ptr [{vt_va}]
        test eax, eax
        jge p1
        neg eax
    p1:
        cmp eax, {mx}
        jle p2
        mov eax, {mx}
    p2:
        mov ecx, eax
        imul ecx, ecx, {DOOR_K}
        cmp ecx, {dmax}
        jle p3
        mov ecx, {dmax}
    p3:
        mov word ptr [ebx + {va + L['CD'] + 10} - nx_va], cx
        mov ecx, eax
        imul ecx, ecx, {AUX_K}
        cmp ecx, {amax}
        jle p4
        mov ecx, {amax}
    p4:
        mov word ptr [ebx + {va + L['CL'] + 12} - nx_va], cx
        neg ecx
        mov word ptr [ebx + {va + L['CR'] + 12} - nx_va], cx
        mov ecx, dword ptr [0x552928]
        imul ecx, ecx, {spin}
        mov word ptr [ebx + {va + L['CF'] + 8} - nx_va], cx
        popad
        popfd
        cmp word ptr [{vt_va}], 0
        je shut
        push 0x7fffff01
        push 0x7fffff02
        ret
    shut:
        push 0x7fffff03
        push 0x7fffff02
        ret
    """
    nx_off = 0
    for _ in range(4):
        s = src.replace('nx_va', str(at_va + 2 + nx_off))
        enc = bytes(ks.asm(s, at_va + 2)[0])
        new = enc.find(b'\xe8\x00\x00\x00\x00') + 5
        if new == nx_off: break
        nx_off = new
    rep = {1: va + L['OPEN'], 2: tk_va, 3: va + L['CLOSED']}
    for k, v in rep.items(): enc = enc.replace(b'\x68' + struct.pack('<I', 0x7fffff00 + k), b'\x68' + struct.pack('<I', v))
    rel = []
    for v in [vt_va] + list(rep.values()):
        k = struct.pack('<I', v); p = enc.find(k)
        while p >= 0: rel.append(2 + p); p = enc.find(k, p + 1)
    return b'\xf0\x00' + enc, sorted(set(rel))


def _x86b(ks, at_va, vt_va, tk_va, open_va, end_va):
    """F35B_3: the cavity object's F0: _PLvtAngle != 0 -> the cavity + fan, else nothing"""
    src = f"""
        cmp word ptr [{vt_va}], 0
        je shut
        push {open_va}
        push {tk_va}
        ret
    shut:
        push {end_va}
        push {tk_va}
        ret
    """
    enc = bytes(ks.asm(src, at_va + 2)[0])
    rel = []
    for v in (vt_va, tk_va, open_va, end_va):
        k = struct.pack('<I', v); p = enc.find(k)
        while p >= 0: rel.append(2 + p); p = enc.find(k, p + 1)
    return b'\xf0\x00' + enc, sorted(set(rel))


def add_lift(d, got, pb, tex_at, log=print):
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    va = code['va']
    tail = bytes(c).find(SIG)
    T = thunks(bytes(d))
    hc = next(t for t in (i + 16 + struct.unpack_from('<h', c, i + 14)[0] for i in range(len(c) - 16)
                          if c[i] == 0xC4 and c[i + 1] == 0) if 6 <= t < len(c) - 2 and c[t] == 0x82 and c[t + 1] == 0)
    HDR = bytes(c[hc - 6:hc])
    a10 = open(os.path.join(HERE, '..', '..', '..', 'PIC', '_A10.PIC'), 'rb').read()
    fan_texture(pb, a10, tex_at)
    cavs, fan, door, aux, door0, aux0, static = parts(got, tex_at)
    SB = static.bytes()
    PB = {'F': fan.bytes(HDR), 'D': door.bytes(HDR), 'L': aux['L'].bytes(HDR), 'R': aux['R'].bytes(HDR)}
    POS = {'F': FAN_C, 'D': HINGE, 'L': AUX_HINGE['L'], 'R': AUX_HINGE['R']}
    KS = 'FDLR'

    def c4(at, pos, target):
        return struct.pack('<BB6h', 0xC4, 0, pos[0], pos[2], pos[1], 0, 0, 0) + struct.pack('<h', target - (at + 16))

    def node(at, x, a, b_):
        """06 plane x = x: eye x >= x -> a then b (as the bays): the far door first"""
        return struct.pack('<BB6h', 0x06, 0, 16384, -x, 0, 0, 0, 0) + struct.pack('<hh', a - (at + 16), b_ - (at + 18))

    # F35B_3: two objects, so the painter tree can put the cavity BEHIND the skin around the opening and the doors
    # in front of it (one box straddling the skin drew the cavity floor over the fuselage sides):
    #   doors:  F0a -> OPEN: CD | node(eL, eR) 00 00 | eL: CL 1E | eR: CR 1E
    #                  CLOSED: 82 + door + aux outer faces (static) 00 00
    #   cavity: F0b -> CAV: cav faces | CF | 00 00 ;  END: 00 00
    #   parts F D L R d l r (HDR + part + 1E)
    def layout(n, nb):
        L = {}; o = tail + n
        L['OPEN'] = o; o += 20                         # node fwd = FWD_SPLIT: the aux doors / the big door
        L['AUXS'] = o
        L['NO'] = o; o += 19
        for k in 'LR': L['e' + k] = o; L['C' + k] = o; o += 17
        L['DOORS'] = o
        L['CD'] = o; o += 17
        L['CLOSED'] = o; o += len(SB) + 2           # F35B_5: static closed doors, 00 00
        o += o % 2
        L['F0B'] = o; o += nb
        mf, mw = cavs[0].bytes(split=1); ab = cavs[1].bytes()
        L['CAV'] = o; o += 20                           # node fwd = FWD_SPLIT: aux pit / main pit, 00 00
        L['AUXP'] = o; o += len(ab) + 1
        L['MAINP'] = o; o += len(mf)
        L['CF'] = o; o += 16
        o += len(mw) + 1
        L['END'] = o; o += 2
        cb = (mf, mw, ab)
        for k in KS:
            L['P' + k] = o + len(HDR); o += len(PB[k]) + 1
        L['FIN'] = o
        return L, cb
    vt0, tk0 = T['_PLvtAngle'], T['do_start_interp']
    n, nb, blen = 0, 0, 0
    for _ in range(8):
        L, cb = layout(n, nb)
        f0, rel = _x86(ks, va + tail, L, va + vt0 + blen, va + tk0 + blen, va)
        fb, relb = _x86b(ks, va + L['F0B'], va + vt0 + blen, va + tk0 + blen, va + L['CAV'], va + L['END'])
        b2 = L['FIN'] - tail - n - nb + len(f0) + len(fb); b2 += b2 % 2
        if len(f0) == n and len(fb) == nb and b2 == blen: break
        n, nb, blen = len(f0), len(fb), b2
    # thunks sit after the signature and move by the block length (blen), so the pushes use the moved values
    assert len(f0) == n and len(fb) == nb, (len(f0), n, len(fb), nb)
    blk = bytearray(f0)
    # F35B_3: eye ahead of the aux doors' front edge -> the aux doors (farther) first, then the big door
    blk += struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, 16384, -FWD_SPLIT) + \
        struct.pack('<hh', L['AUXS'] - (L['OPEN'] + 16), L['DOORS'] - (L['OPEN'] + 18)) + b'\x00\x00'
    blk += node(L['NO'], 1, L['eL'], L['eR']) + b'\x1e'
    for k in 'LR': blk += c4(L['C' + k], POS[k], L['P' + k]) + b'\x1e'
    blk += c4(L['CD'], POS['D'], L['PD']) + b'\x1e'
    blk += SB + b'\x00\x00'
    blk += b'\x00' * (L['F0B'] - tail - len(blk))
    rel = rel + [L['F0B'] - tail + r for r in relb]
    mf, mw, ab = cb
    blk += fb + struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, 16384, -FWD_SPLIT) + \
        struct.pack('<hh', L['AUXP'] - (L['CAV'] + 16), L['MAINP'] - (L['CAV'] + 18)) + b'\x00\x00'
    blk += ab + b'\x1e' + mf + c4(L['CF'], POS['F'], L['PF']) + mw + b'\x1e' + b'\x00\x00'
    for k in KS: blk += PB[k] + b'\x1e'
    blk += b'\x00' * (blen - len(blk))
    assert len(blk) == blen, (len(blk), blen)
    for k in KS: assert blk[L['C' + k] - tail] == 0xC4
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), rel)
    AT['lift'] = tail; AT['L'] = L; AT['cav'] = L['F0B']
    lo, hi = box()
    # F35B_2: the box ends short of the canopy's rear rim (fwd 44 / 45), so the canopy is ordered in front of the
    # opened door from the front (it drew over the canopy)
    hi = (hi[0], min(hi[1], BOX_FMAX), hi[2])
    # F35B_3: the doors' box starts above the skin they close (only the open doors stick out: drawn after the skin
    # seen from above, hidden behind the body from below); the cavity's box sits inside the body, under the opening
    dlo = (lo[0], lo[1], DOOR_BOX_UP)
    clo, chi = CAV_BOX
    log(f'lift: {blen} bytes at {tail:#x}, door {len(door.faces)} faces, fan at PIC {tex_at}, doors box {dlo}..{tuple(round(v,1) for v in hi)}, cavity box {clo}..{chi}')
    return out, {('call', tail): (dlo, hi), ('call', L['F0B']): (clo, chi)}
