#!/usr/bin/env python3
"""F35A_46 (Kuoyi 2026-12-03: "F-35A moving tails and ailerons, like the F-18"): all-moving horizontal tails and
outboard ailerons, the F-22 / F-18 _CS1 logic:

  * stabilators: player = pitch stick (pull -> trailing edge up, 25 deg up / 15 deg down) + differential roll
    (12.5 deg); AI = from the G (f22_stabmove_x86).  Pivot = the x axis through (up -6, fwd STAB_FWD).
  * ailerons: outboard trailing-edge strip of each wing, hinge HINGE (x inboard -> outboard), +-25 deg; player =
    roll stick, AI = bank rate (f18_aileron_x86, 32-entry state table).

The F-35 has its own painter tree (f35_order), so each surface is a boxed object: a block at the CODE tail
`F0 x86 -> C4 (pivot, heading) -> 00 00` called from the tree, its part (range header + 82 + faces) in the local
frame.  The surfaces' faces are taken out of the tree by ctl_hook (the tailplane faces whole; the wing faces cut
along the hinge and the two span ends, the outside pieces stay in the tree).  Vertex slots CTL_SLOT.. are reloaded
by each part (the store / door parts reuse the same free range; no tree face uses it).
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', '..', 'remove_dead', 'f18m_ctl', 'tools')):
    if p not in sys.path: sys.path.insert(0, p)
import f22_stabmove_x86 as SX
import f18_aileron_x86 as AX
import f18_stores as S
from f18g_growler import SIG
from sh_subdivide import pe_sections, insert_blocks

CTL_SLOT = 480
STAB_FWD, STAB_UP = -52, -6            # pivot: ~40 % of the root chord (-41..-67)
# aileron hinge (x, fwd) inboard -> outboard, ~4.5 ahead of the trailing edge (30,-32) -> (55,-25); span x 32..53
HINGE = {'R': ((32, -27), (53, -21)), 'L': ((-31, -27), (-52, -21))}   # the left wing is 1 inboard (-29..-54)
AIL_UP = -5
WING_XMIN, WING_FMAX = 28.5, 10        # outer wing faces (F35C: set by f35c.py for its bigger wing)
STAB_BOX_IN = float(os.environ.get('F35_SBI', 13))
STAB_BOX_R = float(os.environ.get('F35_SBR', 0.7))
SIGN = {'R': -1, 'L': 1}
TABLE = 32
NESTED = {}      # F35C fold: {name: (x, up, fwd) of the parent frame}: that surface is called from the wing-fold panel
AT = {}          # block address of each surface (set by add_ctl)
# F35B_5 (Kuoyi: "the moving surfaces show a gap against the body when neutral; find a stable fix"): FA places a C4
# part to whole units (+-1 off the fixed wing / boom). STATIC0: when the surface's angle is ~0 (|pitch| <= STATIC_T)
# the same faces are drawn statically in the model frame (exactly on the fixed vertices: no gap); else the C4 part.
STATIC0 = True   # F35A_64 / F35C_10: all F-35 builds (Kuoyi 2026-12-07: every moving part)
STATIC_T = 182   # 1 deg


def _is_stab(F):
    P = F['P']
    return (all(abs(q[0]) >= 12 for q in P) and all(q[1] <= -40 for q in P) and all(q[2] <= -5.5 for q in P)
            and max(abs(q[0]) for q in P) >= 30)


def _is_wing_out(F):
    P = F['P']
    return (all(abs(q[0]) >= WING_XMIN for q in P) and all(-7 <= q[2] <= -4 for q in P) and all(q[1] <= WING_FMAX for q in P)
            and all(q[1] >= -35 for q in P) and len({q[0] > 0 for q in P}) == 1)


def _hinge_f(side, x):
    (x0, f0), (x1, f1) = HINGE[side]
    return f0 + (f1 - f0) * (x - x0) / (x1 - x0)


def _clip(poly, fn):
    """Sutherland-Hodgman: keep fn(p) >= 0 (poly: list of 3-arrays, (x, fwd, up))."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        fa, fb = fn(a), fn(b)
        if fa >= 0: out.append(a)
        if (fa >= 0) != (fb >= 0):
            t = fa / (fa - fb); out.append(a + (b - a) * t)
    return out


def _split(F, side):
    """-> (inside pieces, outside pieces) as face dicts with integer points and fitted UVs."""
    s = 1 if side == 'R' else -1
    (x0, _), (x1, _) = HINGE[side]
    xa, xb = sorted((abs(x0), abs(x1)))
    P = [np.array(q, float) for q in F['P']]
    aft = lambda p: _hinge_f(side, p[0]) - p[1]                      # >= 0 aft of the hinge
    fwd = lambda p: p[1] - _hinge_f(side, p[0])
    inx = lambda p: (s * p[0] - xa) if True else 0
    outx = lambda p: (xb - s * p[0])
    pieces_in = [_clip(_clip(_clip(P, aft), inx), outx)]
    pieces_out = [_clip(P, fwd), _clip(_clip(P, aft), lambda p: xa - s * p[0]), _clip(_clip(P, aft), lambda p: s * p[0] - xb)]
    uvfit = None
    if F['uv']:
        A = np.array([[q[0], q[1], 1.0] for q in F['P']]); U = np.array(F['uv'], float)
        uvfit = np.linalg.lstsq(A, U, rcond=None)[0]
    orig = {tuple(int(round(v)) for v in q): (i, uv) for i, (q, uv) in
            enumerate(zip(F['P'], F['uv'] or [None] * len(F['P'])))}

    def mk(poly):
        pts = []
        for p in poly:
            q = tuple(int(round(v)) for v in p)
            if not pts or (q != pts[-1] and q != pts[0]): pts.append(q)
        while len(pts) > 1 and pts[-1] == pts[0]: pts.pop()
        if len(pts) < 3: return None
        a = np.zeros(3); Q = [np.array(q, float) for q in pts]
        for k in range(len(Q)): a += np.cross(Q[k], Q[(k + 1) % len(Q)])
        if np.linalg.norm(a) < 0.5: return None
        idx, uv = [], []
        for q in pts:
            if q in orig:
                idx.append(F['idx'][orig[q][0]]); uv.append(orig[q][1])
            else:
                idx.append(9000)                                  # new point: f35_order.vid shares it by position
                uv.append(tuple(int(round(v)) for v in np.array([q[0], q[1], 1.0]) @ uvfit) if uvfit is not None else None)
        return dict(F, idx=idx, P=pts, uv=uv if F['uv'] else None, ptb=b'', pre=b'')
    ins = [g for g in map(mk, pieces_in) if g]
    outs = [g for g in map(mk, pieces_out) if g]
    return ins, outs


def plan(faces):
    """faces: the final tree faces (after f35a's face hook).  Returns ({key: replacement list}, surfaces)."""
    repl, surf = {}, {'SR': [], 'SL': [], 'AR': [], 'AL': []}
    for F in faces:
        k = (F['o'], tuple(map(tuple, F['P'])))
        if _is_stab(F):
            repl[k] = []; surf['SR' if F['P'][0][0] > 0 else 'SL'].append(F)
        elif _is_wing_out(F):
            side = 'R' if F['P'][0][0] > 0 else 'L'
            ins, outs = _split(F, side)
            if not ins: continue
            repl[k] = outs; surf['A' + side] += ins
    return repl, surf


def hook(repl):
    def h(F):
        if F is None: return None
        k = (F['o'], tuple(map(tuple, F['P'])))
        return repl.get(k, F)
    return h


def _frame(name):
    if name[0] == 'S':
        pos = (0, STAB_UP, STAB_FWD)                                    # C4 (x, up, fwd)
        return pos, 0, (lambda p: (p[0], p[1] - STAB_FWD, p[2] - STAB_UP)), (lambda n: n)
    side = name[1]
    (x0, f0), (x1, f1) = HINGE[side]
    h = math.atan2(-(f1 - f0), x1 - x0)
    if side == 'L': h = math.atan2(f1 - f0, -(x1 - x0))
    ch, sh = math.cos(h), math.sin(h)
    pos = (x0, AIL_UP, f0)
    loc = lambda p: ((p[0] - x0) * ch - (p[1] - f0) * sh, (p[0] - x0) * sh + (p[1] - f0) * ch, p[2] - AIL_UP)
    nl = lambda n: (n[0] * ch - n[2] * sh, n[1], n[0] * sh + n[2] * ch)
    return pos, int(round(math.degrees(h) * 65536 / 360)), loc, nl


def part_bytes(hdr, faces, loc, nl):
    pts = []
    for F in faces:
        for q in F['P']:
            q = tuple(q)
            if q not in pts: pts.append(q)
    L = {q: tuple(int(round(t)) for t in loc(q)) for q in pts}
    b = bytearray(hdr) + struct.pack('<BBHH', 0x82, 0, len(pts), CTL_SLOT * 8)
    b += b''.join(struct.pack('<hhh', *L[q]) for q in pts)
    for F in faces:
        fl = F['fl'] | 0x400
        assert fl & 0x60 and fl & 0x200 and not fl & 0x100, hex(fl)
        n = [max(-32767, min(32767, int(round(t)))) for t in nl(F['nrm'])]
        px, pf, pu = L[tuple(F['P'][0])]
        b += b'\xFC' + struct.pack('<HH', fl, F['col']) + struct.pack('<hhh', *n) + struct.pack('<bbb', px, pu, pf)
        b += bytes([len(F['P'])]) + b''.join(struct.pack('<H', CTL_SLOT + pts.index(tuple(q))) for q in F['P'])
        if fl & 4: b += b''.join(struct.pack('<HH', *t) for t in F['uv'])
    b += b'\x1e'
    return bytes(b)


def box(name, faces):
    P = np.array([q for F in faces for q in F['P']], float)
    lo, hi = P.min(0), P.max(0)
    if name[0] == 'S':
        r = (max(abs(P[:, 1] - STAB_FWD).max(), 1) * math.sin(math.radians(25)) + 0.5) * STAB_BOX_R
        lo[2], hi[2] = STAB_UP - r, STAB_UP + r
        if lo[0] > 0: lo[0] = max(lo[0], STAB_BOX_IN)       # the root edge touches the boom side: keep the box
        else: hi[0] = min(hi[0], -STAB_BOX_IN)              # off the boom walls (they sort as faces)
    else:
        lo[2], hi[2] = AIL_UP - 3.5, AIL_UP + 2.5
    return tuple(float(v) for v in lo), tuple(float(v) for v in hi)


def add_ctl(d, surf, log=print):
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    va = code['va']
    tail = bytes(c).find(SIG)
    thunk_old = S.find_thunk(c, tail)
    hc = next(t for t in (i + 16 + struct.unpack_from('<h', c, i + 14)[0] for i in range(len(c) - 16)
                          if c[i] == 0xC4 and c[i + 1] == 0) if 6 <= t < len(c) - 2 and c[t] == 0x82 and c[t + 1] == 0)
    HDR = bytes(c[hc - 6:hc])
    names = ['SR', 'SL', 'AR', 'AL']
    # F35C_10: a surface called from the fold panel (NESTED) gets two blocks: the nested one (panel frame, called
    # while the panel turns: no static branch) and a model-frame one `nm0` (called by the panel's static spread path)
    if STATIC0: names += [nm + '0' for nm in names if nm in NESTED]
    parts = {}
    for nm in names:
        pos, hdg, loc, nl = _frame(nm[:2])
        if nm in NESTED: pos = tuple(a - b for a, b in zip(pos, NESTED[nm]))
        parts[nm] = (pos, hdg, part_bytes(HDR, surf[nm[:2]], loc, nl))
    STAT = {}
    if STATIC0:
        for nm in names:
            if nm in NESTED: continue
            STAT[nm] = part_bytes(b'', surf[nm[:2]], lambda p: p, lambda n: n)[:-1] + b'\x00\x00'

    def layout(tk_guess):
        blk = bytearray(); rel = []; at = {}
        tbl = tail + len(blk); blk += bytes(TABLE * 8)
        for nm in names:
            pos, hdg, pb = parts[nm]
            a = tail + len(blk); at[nm] = a
            # sizes settle in two passes (the x86 encodes the C4 address)
            n = 0
            for _ in range(4):
                f0 = _x86(ks, nm[:2], va + a, va + a + n, va + tk_guess, va + tbl)
                if nm in STAT:
                    st = a + n + 18 + len(pb) + len(pb) % 2
                    f0 = f0[:-11] + _static_g(va + a + n, va + st, va + tk_guess)
                if len(f0) == n: break
                n = len(f0)
            c4 = a + n
            part_at = c4 + 16 + 2 + len(HDR)
            blk += f0 + struct.pack('<BB6h', 0xC4, 0, *pos, hdg, 0, 0) + struct.pack('<h', part_at - (c4 + 16)) + b'\x00\x00'
            rel += [a - tail + n - 10, a - tail + n - 5]
            if nm in STAT: rel += [a - tail + n - 44 + k for k in (3, 14, 23, 28)]
            blk += pb + b'\x00' * (len(pb) % 2)
            if nm in STAT:
                assert tail + len(blk) == st
                blk += STAT[nm] + b'\x00' * (len(STAT[nm]) % 2)
        return blk, rel, at
    blk, rel, at = layout(thunk_old)
    L = len(blk)
    blk, rel, at = layout(thunk_old + L)
    assert len(blk) == L
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), rel)
    AT.clear(); AT.update(at)
    boxes = {('call', at[nm]): box(nm, surf[nm]) for nm in names if nm not in NESTED and nm[:2] not in NESTED}
    log(f'ctl: {L} bytes, faces ' + ', '.join(f'{nm} {len(surf[nm[:2]])}' for nm in names))
    return out, boxes


def _static_g(c4_va, st_va, tk, field=10):
    """replaces the closing `push c4; push tk; ret`: |C4 angle field| <= STATIC_T -> the static faces, else the C4
    (relocs at +3 +14 +23 +28 +34 +39)"""
    a = struct.pack('<I', c4_va + field)
    g = b'\x66\x81\x3d' + a + struct.pack('<h', -STATIC_T) + b'\x7c\x16'
    g += b'\x66\x81\x3d' + a + struct.pack('<h', STATIC_T) + b'\x7f\x0b'
    g += b'\x68' + struct.pack('<I', st_va) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    g += b'\x68' + struct.pack('<I', c4_va) + b'\x68' + struct.pack('<I', tk) + b'\xc3'
    assert len(g) == 44
    return g


def _x86(ks, nm, at_va, c4_va, tk, tbl_va):
    if nm[0] == 'S':
        return SX.x86(ks, at_va, c4_va, tk, nm[1])
    return AX.x86(ks, at_va, c4_va, tk, SIGN[nm[1]], tbl_va)
