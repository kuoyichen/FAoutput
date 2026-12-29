#!/usr/bin/env python3
"""F-16 stores and pylons (Kuoyi 2026-12-28, stage 2: his F16C.PT, tools/shgen/f16/pt/F16C_kuoyi.PT).

Same machinery as f18_stores.py / f15_stores.py: the SH reads the drawn aircraft's stations at run time and draws the
loaded weapon's shape (pylons only while their station holds a weapon type, tanks gone when dropped).
His PT (x, up, fwd = weapon centre / FA launch point):
  hp4  (0, -14, 1)     centreline   F350 tank (also bombs)
  hp5  (21, -7, 9)  x2 inner wing  F350 tanks / heavy stores
  hp6  (32, -7, 2)  x2 mid wing    AGM-88
  hp7  (43, -7, -3) x2 outer wing  AIM-9
  hp8  (52, 1, -9)  x2 wingtip     AIM-120 (wingtip launcher rail always drawn: it is part of the real wing tip)
  hp10 (8, -10, 33) / hp11 (-8, -10, 33)  AEMP1 = intake-side pods (Sniper / LITENING / LANTIRN / MS-110: one shape,
                    small, round nose, flat back, on a tiny pylon under the intake corner)
Shapes: all low-poly (Kuoyi's F15E_2 style: FA's own models made the store block 28 KB; the file must stay < 64 KB with
the gear / flame / surfaces): AIM-9, AIM-120 (also AIM-7 / AGM-88: same outline, band yellow / blue / red, Kuoyi's wish),
Mk-82/83/84 (green, yellow band), GBU-12 Paveway, GBU-31 JDAM, Harpoon, tank, LAU rocket pod, intake pod.
usage: python3 f16_stores.py IN.SH OUT.SH [--static]
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import f18_stores as S
import fa_weapons
import copy as _copy
_snap = {k: (_copy.copy(v) if isinstance(v, (list, dict, set)) else v) for k, v in vars(S).items() if not k.startswith('__')}
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'a4'))
import a4_stores as _A4                      # only for xfin (S-3 Harpoon); undo its changes to f18_stores
for _k, _v in _snap.items(): setattr(S, _k, _v)
from f18g_growler import lathe, orient, FLAT, GREY, DARK

NONE, T, A9, AAM, ARM, LGB, BOMB, AIM7, AIM54, JDAM = range(10)
MK83, MK84, ROCKET, HARP, POD, MAV = range(10, 16)
GREEN, YELLOW, RED, BLUE = 108, 164, 161, 170
BOMBFIX = os.environ.get('BOMBFIX', '0') == '1'   # F16XL_8: bomb fins both sides + green JDAM tail fins (C/D after Kuoyi OKs XL)


def _plain(VF, top):
    fa_weapons.LAST_GROUPS = None; fa_weapons.LAST_TOP = top
    return VF


def tank():
    """F-16 370 / 300 gal tank: octagon r 3.5, 44 long, pointed both ends; origin = top"""
    r = 3.5; e = r * .7
    sec = [(0, r), (e, e), (r, 0), (e, -e), (0, -r), (-e, -e), (-r, 0), (-e, e)]
    V, F, _ = lathe(sec, [(22, 0, -r), (16, .6, -r), (9, .95, -r), (-10, 1, -r), (-17, .6, -r), (-22, 0, -r)], 157)        # Kuoyi F16_23: dark grey 157, one step darker than the pods (156)
    return _plain((V, F), 3.5)


def body(stations, col, sec, fins=(), band=None, fcol=None):
    """low-poly store (Kuoyi's F15E_2 style, approved for when the SH is short of room): lathe of `sec` at
    [(fwd, scale)] stations, origin = store top; band = (station index) whose segment gets the band colour;
    fins = [(front fwd, rear fwd, span)] two-sided triangles from the section corners (stations must exist there)"""
    top = max(z for x, z in sec)
    V, F, rings = lathe(sec, [(f, k, -top) for f, k in stations], col)
    V, F = list(V), list(F)
    n = len(sec)
    if band is not None:
        # lathe orders faces segment by segment (n per segment) before the end caps
        for k in range(band * n, band * n + n): F[k] = (F[k][0], band_col[0], F[k][2])
    fw = [f for f, k in stations]
    for f0, f1, span in fins:
        a, b = fw.index(f0), fw.index(f1)
        for j, (x, z) in enumerate(sec):
            L = (x * x + z * z) ** .5
            if L < max(abs(x), abs(z)) * 1.05 and len(sec) > 4 and (x and z): continue   # octagon: fins on 4 corners only
            V.append((round(x + x / L * span), f1, round(z - top + z / L * span)))
            tri = [rings[a][j], rings[b][j], len(V) - 1]
            F.append((fa_weapons.TWO_SIDED, fcol or DARK, tri))          # thin fin: one face, both sides
    return _plain((V, F), 0)


band_col = [YELLOW]
SQ1 = [(1, 1), (1, -1), (-1, -1), (-1, 1)]          # square section r 1, corners on the diagonals -> X fins


def lp(stations, col, sec, fins, band, bcol, fcol=None):
    def f():
        band_col[0] = bcol
        return body(stations, col, sec, fins, band, fcol)
    return f


def dia(rx, ru):
    return [(0, ru), (rx, 0), (0, -ru), (-rx, 0)]


# missiles: square r 1 (X fins clear of the pylon / rail); AIM-120 / AIM-7 / AGM-88 = one outline, band colour differs
AMR = [(18, 0), (13, 1), (10, 1), (2, 1), (-2, 1), (-15, 1), (-18, 1)]
AMR_FINS = [(2, -2, 1), (-15, -18, 2)]
AMR_BAND = 1
aam = lambda c: lp(AMR, S.WHITE, SQ1, AMR_FINS, AMR_BAND, c, GREY)


def band_part(col):
    """AIM-7 / AGM-88 (Kuoyi: the AIM-120 outline, another band colour): a part that C4-calls the AIM-120 part and then
    draws its band ring again in `col` on the same faces (drawn after, so it covers the yellow ring). ~200 B instead of a
    whole missile per kind. Its own vertices sit above the AIM-120 part's slots."""
    def build(HDR):
        import struct
        from f14_nose import face_bytes
        V, F = S.SHAPES[AAM]()
        bandF = [(fl, col, q) for fl, c, q in F if c in FA_BAND]
        assert len(bandF) >= 4, len(bandF)
        used = sorted({i for f in bandF for i in f[2]}); m = {v: k for k, v in enumerate(used)}
        RB = S.BASE + len(V) + 4
        b = bytearray(struct.pack('<BBHH', 0x82, 0, len(used), RB * 8) + b''.join(struct.pack('<hhh', *V[i]) for i in used))
        link = len(b)
        b += struct.pack('<BB6h', 0xC4, 0, 0, 0, 0, 0, 0, 0) + b'\0\0'
        for fl, c, idx in bandF:
            b += face_bytes(fl, c, [RB + m[i] for i in idx], [V[i] for i in idx])
        b += b'\0\0'
        b += b'\0' * (len(b) % 2)
        return HDR + bytes(b), [(link, AAM)]
    return build
aim9 = lp([(15, 0), (11, 1), (9, 1), (7, 1), (5, 1), (-11, 1), (-14, 1)], S.WHITE, SQ1, [(9, 7, 1), (-11, -14, 2)], 3, YELLOW, GREY)
harpoon = lp([(18, 0), (14, 1), (6, 1), (4, 1), (-6, 1), (-10, 1), (-15, 1), (-18, 1)], S.WHITE, [(2, 2), (2, -2), (-2, -2), (-2, 2)],
             [(4, -6, 3), (-15, -18, 2)], 2, RED, GREY)


def bomb(L, rx, ru, fin):
    """Mk-80 series bomb: diamond body, ogive nose, yellow nose band, + tail fins; L long, centred"""
    h = L / 2
    st = [(round(h), 0), (round(h * .55), .8), (round(h * .4), .9), (round(h * .1), 1), (round(-h * .6), 1), (round(-h), .45)]
    return lp(st, GREEN, dia(rx, ru), [(round(-h * .6), round(-h), fin)], 1, YELLOW, GREEN)


def lgb():
    """GBU-12 Paveway II: seeker + canards on a Mk-82, pop-out tail wings"""
    band_col[0] = YELLOW
    return body([(17, .3), (14, .5), (12, 1), (10, 1), (8, 1), (-10, 1), (-14, .7)], GREEN, dia(2, 2.5),
                [(12, 10, 2), (-10, -14, 4)], 3, GREEN)


def jdam():
    """GBU-31 JDAM: Mk-84 body (diamond, green, yellow nose band), side strakes, grey tail cone with X fins"""
    band_col[0] = YELLOW
    V, F = body([(18, 0), (10, .8), (8, .9), (0, 1), (-12, 1), (-20, .5)], GREEN, dia(3, 4), (), 1)
    V, F = list(V), list(F)
    def fin(q, col=GREY):
        i = len(V); V.extend(q); idx = list(range(i, i + len(q)))
        F.append((fa_weapons.TWO_SIDED, col, idx))
    for sx in (1, -1):
        fin([(3 * sx, 2, -4), (3 * sx, -8, -4), (4 * sx, -7, -4), (4 * sx, 1, -4)])          # strakes
    for sx, su in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        fin([(sx, -15, -4 + su), (sx, -20, -4 + su), (4 * sx, -21, -4 + 4 * su), (4 * sx, -18, -4 + 4 * su)], GREEN if BOMBFIX else GREY)   # X tail fins (Kuoyi F16XL_8: green)
    return _plain((V, F), 0)


LAU_UV = (144, 188, 175, 219)      # free block of the final _F16.PIC (FF, no face uses it): f16_lau_pic.py paints the tubes


def rocket_pod():
    """LAU-61 / LAU-10 rocket pod: octagon 4 wide, 24 long, flat dark back; front cap = the LAU tube-mouth picture
    (Kuoyi F16_28 "small black holes, as on the A-6": a4_stores HOLE face -> textured cap on LAU_UV)"""
    sec = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
    V, F, _ = lathe(sec, [(12, 1, -2), (-12, 1, -2)], GREY)
    F = list(F); F[-1] = (F[-1][0], DARK, F[-1][2]); F[-2] = (F[-2][0], _A4.HOLE, F[-2][2])
    return _plain((V, F), 0)


def pod():
    """intake-side pod (Sniper / LITENING / LANTIRN / MS-110): octagon 4 wide, 22 long, round nose, flat dark back"""
    sec = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
    V, F, _ = lathe(sec, [(11, 0, -2), (9, 1, -2), (-11, 1, -2)], DARK)         # Kuoyi F16_19: dark grey
    return _plain((V, F), 0)


_harpn = _A4.xfin('HARPN.SH')


def harpoon_s3():
    """Kuoyi F16_19: the S-3's Harpoon (s3_stores: FA HARPN.SH with X fins, second face of each fin pair turned over)"""
    V, F = _harpn()
    seen = set(); F = list(F)
    for k, js in (fa_weapons.LAST_GROUPS or {}).items():
        if k == 'body': continue
        for j in js:
            fl, col, q = F[j]; key = tuple(q)
            if key in seen: F[j] = (fl, col, q[::-1])
            seen.add(key)
    return V, F


# Kuoyi F16_19 "bombs too ugly, use the F-14's": FA / Kuoyi's symmetric MK82 / MK83 / MK84.SH (as on the F-14);
# AIM-54 ("never carried, don't draw") -> name entry 'AIM-5' = NONE (the AIM54 shape stays in SHAPES: kind numbers)
# Kuoyi F16_15 "missiles not as nice as the stock ones": FA's own SIDEM / AMRAM are back (diamond body with 4 baked face
# shades, dark seeker, bigger + fins) - they cost only ~200 B more each than the low-poly ones
FA_BAND = (190, 171, 162)          # AMRAM.SH band ring faces (fwd 1..3), repainted for AIM-7 / AGM-88
S.SHAPES.update({T: tank, A9: S._W('SIDEM.SH', 29), AAM: S._W('AMRAM.SH', 37), ARM: S._W('AMRAM.SH', 37),
                 AIM7: S._W('AMRAM.SH', 37), AIM54: S._W('AMRAM.SH', 37), LGB: lgb,
                 BOMB: S._W('MK82.SH', 21), MK83: S._W('MK83.SH', 28), MK84: S._W('MK84.SH', 36), JDAM: jdam,
                 ROCKET: rocket_pod, HARP: harpoon_s3, POD: pod})
# dead-space scan F16_20: kinds no name / slot uses (BOMB after F16_20, AIM54) still got a full part (1312 + 1476 B):
# a tiny hidden part keeps the kind numbers
S.SHAPES[BOMB] = S.SHAPES[AIM54] = _A4._empty


def two_sided_fins(fn):
    """Kuoyi F16XL_8 "注意所有炸彈外掛的單面顯示與穿透": FA's bomb fins are thin pairs of one-sided faces, and
    fa_weapons.load turns both faces of a pair the same way (orient by the centre: a fin through the axis has no outside),
    so each fin showed from one side only and you saw through it from the other.  Per fin plane (all x or all up equal)
    and cluster of touching faces: if every face winds the same way, all but the biggest are turned over (the other side
    of a fin = the faces that are not its full outline); a lone face gets a turned-over copy.  Zero-area faces (points on a
    line: the A-7 filler crash) are dropped."""
    def area(V, q, ax):
        a, b = [(0, 1), (0, 2), (1, 2)][[2, 1, 0][ax]]
        return sum(V[q[k]][a] * V[q[(k + 1) % len(q)]][b] - V[q[(k + 1) % len(q)]][a] * V[q[k]][b] for k in range(len(q))) / 2
    def f():
        V, Fs = fn()
        top, grp = fa_weapons.LAST_TOP, fa_weapons.LAST_GROUPS
        out = []; planes = {}
        for fl, col, q in Fs:
            ax = next((a for a in (0, 2) if len({V[i][a] for i in q}) == 1), None)
            if ax is not None and abs(area(V, q, ax)) < 1e-9: continue          # a line
            if ax is None:
                cr = [0, 0, 0]
                for k in range(len(q)):
                    p0, p1 = V[q[k]], V[q[(k + 1) % len(q)]]
                    cr[0] += p0[1] * p1[2] - p0[2] * p1[1]; cr[1] += p0[2] * p1[0] - p0[0] * p1[2]; cr[2] += p0[0] * p1[1] - p0[1] * p1[0]
                if sum(c * c for c in cr) < 1e-9: continue
                out.append((fl, col, q)); continue
            planes.setdefault((ax, V[q[0]][ax]), []).append([fl, col, list(q)])
        for (ax, val), fs in planes.items():
            cl = []                                                               # clusters of faces sharing a vertex
            for fc in fs:
                hit = [c for c in cl if any(set(fc[2]) & set(g[2]) for g in c)]
                new = [fc] + [g for c in hit for g in c]
                cl = [c for c in cl if c not in hit] + [new]
            for c in cl:
                sg = [area(V, g[2], ax) > 0 for g in c]
                if len(c) == 1:
                    out += [tuple(c[0]), (c[0][0], c[0][1], c[0][2][::-1])]; continue
                if all(sg) or not any(sg):
                    big = max(range(len(c)), key=lambda j: abs(area(V, c[j][2], ax)))
                    for j in range(len(c)):
                        if j != big: c[j][2] = c[j][2][::-1]
                out += [tuple(g) for g in c]
        fa_weapons.LAST_TOP, fa_weapons.LAST_GROUPS = top, grp
        return V, out
    return f


if BOMBFIX: S.SHAPES[MK83], S.SHAPES[MK84] = two_sided_fins(S.SHAPES[MK83]), two_sided_fins(S.SHAPES[MK84])
_mav = _A4.xfin('MAVRK.SH')                  # F16_27: AGM-65 Maverick = FA MAVRK.SH with X fins (as on the A-4)
S.SHAPES[MAV] = _mav
# F16CCV (Kuoyi 2026-12-29 "取消進氣口下方兩個夾艙的SH空間"): NOPOD=1 = no intake pods / pod pylons; the POD kind stays in
# SHAPES as an empty part (kind numbers must not shift) and the "EM A" name maps to NONE
NOPOD = os.environ.get('NOPOD') == '1'
if NOPOD: S.SHAPES[POD] = _A4._empty


# Kuoyi 2026-12-29 (F16CC external-view crash, dumps 17244 / 18004: FA's flat filler 0x4C6ECC on the thin MK-83 fuze quad):
# "拆所有外掛的細長面" - every untextured store face with 4+ corners and a corner closer than STSPLIT_T to its neighbours'
# line is drawn as triangles (sh_crashfix fan).  Face groups (X fins) follow their faces.
STSPLIT_T = float(os.environ.get('STSPLIT_T', '0.6'))


def _split_thin(fn):
    def f(*a, **k):
        r = fn(*a, **k)
        if STSPLIT_T <= 0: return r
        V, F = r[0], r[1]
        import numpy as _np, sh_crashfix as _C
        out, m = [], {}
        for j, (fl, col, q) in enumerate(F):
            q = list(q)
            while len(q) > 3 and not fl & 4:          # a corner ON its neighbours' line: drop it (same outline, 2 B less)
                P = _np.array([V[i] for i in q], float); n = len(q)
                d = [_np.linalg.norm(_np.cross(P[i] - P[i-1], P[(i+1) % n] - P[i-1])) for i in range(n)]
                i = min(range(n), key=d.__getitem__)
                if d[i] > 1e-6: break
                del q[i]
            P = _np.array([V[i] for i in q], float)
            if len(q) >= 4 and not fl & 4 and _C.metric(P) < STSPLIT_T:
                m[j] = [len(out) + t for t in range(len(q) - 2)]
                out += [(fl, col, [q[a_], q[b_], q[c_]]) for a_, b_, c_ in _C.triangulate(P)]
            else:
                m[j] = [len(out)]; out.append((fl, col, q))
        if fa_weapons.LAST_GROUPS:
            fa_weapons.LAST_GROUPS = {g: [n for j in js for n in m[j]] for g, js in fa_weapons.LAST_GROUPS.items()}
        return (V, out) + tuple(r[2:])
    return f


if STSPLIT_T > 0:
    for _k in list(S.SHAPES): S.SHAPES[_k] = _split_thin(S.SHAPES[_k])
S.XFIN_KINDS = (HARP, MAV)
_A4.LAU_UV = LAU_UV
S.faces_bytes = _A4.faces_bytes          # HOLE faces -> textured LAU cap (restored away by the snapshot above)
S.RAW_PARTS = {ARM: band_part(RED), AIM7: band_part(BLUE)}
S.FALL_NSTATE = 16                 # tracked aircraft for the falling-tank effect (128 = 6 KB of state for 3 tanks)

# ---------------------------------------------------------------- name table: 4 letters + 5th + 6th char, first match
NAMES6 = [(b'AIM-', b'5', None, NONE), (b'AIM-', b'9', None, A9), (b'AIM-', b'7', None, AIM7), (b'AIM-', None, None, AAM),
          (b'AGM-', b'8', b'4', HARP), (b'AGM-', b'6', None, MAV), (b'AGM-', None, None, ARM),
          (b'GBU-', b'3', None, JDAM), (b'GBU-', None, None, LGB),
          (b'MK-8', b'4', None, MK84), (b'MK-8', None, None, MK83),   # Kuoyi F16_20: no Mk-82 shape, Mk-83 instead
          (b'MK-2', None, None, MK83), (b'CBU-', None, None, MK83),
          (b'LAU-', None, None, ROCKET), (b'Mk 4', None, None, ROCKET), (b'EM A', None, None, NONE if NOPOD else POD)]


def name_table():
    t = b''
    for pre, c5, c6, k in NAMES6: t += pre + (c5 or b'\0') + (c6 or b'\0') + bytes([k])
    return t + b'\0' * 4


S.name_table = name_table
_asm = S.asm
_OLD_LOAD = 'mov dl, byte ptr [esi + 4]'
_OLD_CMP = '''        mov al, byte ptr [esi + 4]
        test al, al
        je HIT
        cmp al, dl
        je HIT
    NEXT:
        add esi, 6
        jmp LOOP
    HIT:
        movzx eax, byte ptr [esi + 5]'''
_NEW_CMP = '''        mov al, byte ptr [esi + 4]
        test al, al
        je HIT
        cmp al, dl
        jne NEXT
        mov al, byte ptr [esi + 5]
        test al, al
        je HIT
        cmp al, dh
        je HIT
    NEXT:
        add esi, 7
        jmp LOOP
    HIT:
        movzx eax, byte ptr [esi + 6]'''
_seen = set()


def asm6(src, addr=0):
    if _OLD_LOAD in src: src = src.replace(_OLD_LOAD, 'mov dx, word ptr [esi + 4]'); _seen.add('load')
    if _OLD_CMP in src: src = src.replace(_OLD_CMP, _NEW_CMP); _seen.add('cmp')
    return _asm(src, addr)


S.asm = asm6

# ---------------------------------------------------------------- stations
WING_UNDER = 0                     # wing lower surface (up 0, upper 2) from x 15 to the tip x 50
PT = {4: (0, -14, 1), 5: (21, -7, 9), 6: (32, -7, 2), 7: (43, -7, -3), 8: (52, 1, -15), 10: (8, -10, 33)}
# hp10/11: his PT point (8, -10, 33) 1 out so the short 45 deg pylon fits between the pod and the intake chamfer (Kuoyi: close)
XL = os.environ.get('XL') == '1'   # F-16XL (f16_xl.py): stations under the cranked-arrow wing, pods 14 forward (plug)
if XL:
    PT = {4: (0, -14, 1), 5: (17, -7, 0), 6: (26, -7, -12), 7: (35, -5, -24), 8: (int(os.environ.get('XL_TIPX', '49')), 1, int(os.environ.get('XL_TIPF', '-32'))),
          10: (8, -10, 47)}         # F16XL_7: tip missile x 50 -> 49, F16XL_8: 3 back, fwd -32 -> -35 (Kuoyi)
TIP_DOWN = int(os.environ.get('TIP_DOWN', '0'))   # wingtip missile lower than the PT point (0 = his point)
DEF = {4: T, 5: T, 6: ARM, 7: A9, 8: AAM, 10: POD}


PY_SCALE = float(os.environ.get('PY_SCALE', '0.5'))   # Kuoyi F16_14: wing pylons half as tall (stores hang higher)


def att(st, side=1):
    x, u, f = PT[st]
    if st == 8: u -= TIP_DOWN
    top = u + S.top_of(DEF[st])
    if st in (5, 6, 7): top = WING_UNDER - round((WING_UNDER - top) * PY_SCALE)
    return (side * x, round(top), f)


# Kuoyi F16_16: the loadout screen shows only 6 hardpoints, so his PT moves the gun (hp3) to the end: FA station index =
# PT hardpoint index - 1 for the stores (pt/F16C.PT: hp3 C, 4..7 wing pairs, 8 EA6R.SEE, 9 / 10 pods, 11 gun)
STN = {4: 3, 5: 4, 6: 5, 7: 6, 8: 7, 10: 9, 11: 9}   # F16_26: pods = ONE symmetric hardpoint (hp9, qty 2), gun hp10
S.SLOTS = {'C4': (STN[4], 1, T, att(4))}
for st in (5, 6, 7, 8):
    S.SLOTS['R%d' % st] = (STN[st], 2, DEF[st], att(st, 1))
    S.SLOTS['L%d' % st] = (STN[st], 1, DEF[st], att(st, -1))
S.SLOTS['PR'] = (STN[10], 1, POD, att(10, 1))   # F16_27: right first (one pod = right side)
S.SLOTS['PL'] = (STN[11], 2, POD, att(10, -1))   # rank 2: drawn with 2 pods, its pylon too (S.PYLON_RANK)
S.PYLON_RANK = ('PL',)
if NOPOD:
    del S.SLOTS['PR'], S.SLOTS['PL']; S.PYLON_RANK = ()
# kinds each slot can draw (a C4 list per slot and kind costs 18 B); AIM54 is never chosen (no "AIM-5" name entry)
S.SLOT_KINDS = {'C4': [T, LGB, MK83, MK84, JDAM, POD]}
for s in 'RL':
    S.SLOT_KINDS[s + '5'] = [MAV, T, AAM, ARM, LGB, MK83, MK84, JDAM, ROCKET, HARP]
    S.SLOT_KINDS[s + '6'] = [MAV, AAM, ARM, AIM7, LGB, MK83, MK84, JDAM, ROCKET, HARP]
    S.SLOT_KINDS[s + '7'] = [MAV, A9, AAM, ARM, AIM7, ROCKET, LGB, MK83, MK84, JDAM]   # F16_26: heavy bombs on every
    # store station except the wingtips and the intake pods (Kuoyi)
    S.SLOT_KINDS[s + '8'] = [A9, AAM, AIM7]
S.SLOT_KINDS['PR'] = S.SLOT_KINDS['PL'] = [POD]
if NOPOD:
    del S.SLOT_KINDS['PR'], S.SLOT_KINDS['PL']; S.SLOT_KINDS['C4'].remove(POD)

BELLY = -10                        # belly / intake bottom under the centreline tank
INTAKE_CORNER = -8                 # intake lower outer chamfer (8,-6)-(6,-9) above / inboard of the pod


def wing_le(x):                    # wing leading edge (14, 20) -> (50, 1)
    if XL:                         # 70 deg (13, 42) -> crank (33, -16), outer (33, -16) -> (48, -29)
        x = abs(x)
        return 42 - (x - 13) * 58 / 20 if x <= 33 else -16 - (x - 33) * 13 / 15
    return 20 - (abs(x) - 14) * 19 / 36


def flap_hinge(x):                 # flaperon hinge (11, -12) -> (40, -15); fixed tip panel behind it farther out
    if XL: return -34 - (min(abs(x), 36) - 11) / 25
    return -12 - (min(abs(x), 40) - 11) * 3 / 29


def solid(sections, col=GREY):
    """closed slab from sections [(x out, up out, x in, up in, fwd front, fwd rear)], top to bottom"""
    V = []
    for xo, uo, xi, ui, f0, f1 in sections:
        V += [(xo, f0, uo), (xo, f1, uo), (xi, f0, ui), (xi, f1, ui)]
    F = []
    for k in range(len(sections) - 1):
        a, b = 4 * k, 4 * k + 4
        seg = [(FLAT, col, [a, a + 1, b + 1, b]), (FLAT, col, [a + 2, a + 3, b + 3, b + 2]),
               (FLAT, col, [a, a + 2, b + 2, b]), (FLAT, col, [a + 1, a + 3, b + 3, b + 1])]
        if k == len(sections) - 2: seg.append((FLAT, col, [b, b + 1, b + 3, b + 2]))   # bottom cap (top is in the wing)
        cen = [sum(V[i][j] for i in range(a, b + 4)) / 8 for j in range(3)]
        F += orient(V, seg, cen)
    return V, F


PW = (0, 1)        # pylon 1 wide: right x centre..+1, left -1..centre


def wing_pylon(slot, front, rear):
    """pylon from the store top (up 0, part origin) into the wing (1 above its lower surface), 1 thick.
    Kuoyi F16_14 (photo of F-16 pylons): side view a trapezoid, long bottom, short top: the front edge slopes up and back
    (top chord ~60 % of the bottom), never ahead of the wing leading edge; rear end ahead of the flaperon hinge"""
    x, u, f = S.SLOTS[slot][3]
    H = round(WING_UNDER + 1 - u)
    ft = min(front - round(.4 * (front - rear)), round(wing_le(x + PW[1]) - 1 - f)); rt = max(rear + 1, round(flap_hinge(x) + 1 - f))
    xo, xi = (PW[1], PW[0]) if x > 0 else (-PW[0], -PW[1])
    return solid([(xo, H, xi, H, ft, rt), (xo, 0, xi, 0, front, rear)])


def tip_rail(slot):
    """wingtip launcher: slab from the wing tip edge (x 50) to the missile centre line, on the missile top, under the
    tip: x 50..53 (right), up 0..1 (top 1 = wing mid plane), fwd -20..2"""
    x, u, f = S.SLOTS[slot][3]
    s = 1 if x > 0 else -1
    x0, x1 = 50 - abs(x), 1          # part coordinates (origin = missile top)
    xs = (x0, x1) if s > 0 else (-x1, -x0)
    top = round(1 - u)
    V = [(X, F_, U) for X in xs for F_ in (2 - f, -20 - f) for U in (min(0, top - 1), top)]
    q = [[0, 1, 3, 2], [4, 5, 7, 6], [0, 1, 5, 4], [2, 3, 7, 6], [0, 2, 6, 4], [1, 3, 7, 5]]
    cen = [sum(v[k] for v in V) / 8 for k in range(3)]
    return V, orient(V, [(FLAT, GREY, f_) for f_ in q], cen)


def mini_pylon(slot):
    """tiny pod pylon, Kuoyi F16_15: 45 deg up and inboard from the pod's upper inner facet to the intake's lower
    chamfer (world (7,-7)-(6,-8), 1 inside it); slab cross-section (x, up) bottom (-1,0)-(-2,-1), top (-2,1)-(-3,0) in
    part coordinates (origin = pod top centre); bottom fwd -4..4, top -3..3"""
    x, u, f = S.SLOTS[slot][3]
    s = 1 if x > 0 else -1
    return solid([(-2 * s, 1, -3 * s, 0, 3, -3), (-1 * s, 0, -2 * s, -1, 4, -4)])


_hc = BELLY + 1 - S.SLOTS['C4'][3][1]
S.PYLONS = {
    'pyW5R': wing_pylon('R5', 8, -10), 'pyW5L': wing_pylon('L5', 8, -10),
    'pyW6R': wing_pylon('R6', 8, -9), 'pyW6L': wing_pylon('L6', 8, -9),
    'pyW7R': wing_pylon('R7', 7, -8), 'pyW7L': wing_pylon('L7', 7, -8),
}
if not NOPOD: S.PYLONS.update({'pyPR': mini_pylon('PR'), 'pyPL': mini_pylon('PL')})


def pylon_units():
    out = []
    for s in ('R5', 'L5', 'R6', 'L6', 'R7', 'L7'):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, 'pyW%s%s' % (s[1], s[0]), (x, u, f), round(WING_UNDER + 1)))
    # Kuoyi F16_22: no wingtip launcher, the missile sits right on the tip. F16_23: x back to 52 (body x 51..53): at 51 the
    # stock tip rail ridge (51, up 1, fwd -23..5) ran inside the missile body and showed through it
    for s, part in (() if NOPOD else (('PR', 'pyPR'), ('PL', 'pyPL'))):
        x, u, f = S.SLOTS[s][3]
        out.append(('py' + s, part, (x, u, f), INTAKE_CORNER + 1))
    # Kuoyi F16_24: no centreline pylon (the store top is on the belly already)
    return out


S.PYLON_UNITS = pylon_units
S.FALL_SLOTS = {'C4': 0, 'R5': 1, 'L5': 2}
# spine / CFT variants (Kuoyi 2026-12-29: centreline tank only, no wing tanks): FALL_C4ONLY=1 keeps only the centre
# tank's falling effect (state 16 x 1 x 16 B instead of x 3: -512 B, room for the thin-face split on the full F16I)
if os.environ.get('FALL_C4ONLY') == '1': S.FALL_SLOTS = {'C4': 0}

if __name__ == '__main__':
    S.main()
    assert _seen == {'load', 'cmp'}, _seen

