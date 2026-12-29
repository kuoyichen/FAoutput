#!/usr/bin/env python3
"""F-16XL (Kuoyi 2026-12-29) from F16_8 by vertex moves + in-place byte patches only (stock BSP kept, no new faces).

Reference: General Dynamics F-16XL 3-view (ref/variants/f16xl_3view.png, 54.16 ft long, 32.4 ft span, cranked arrow
wing 70 deg inboard / 50 deg outboard leading edge, no horizontal tail) and Wikipedia (fuselage stretched 56 in by two
plugs).  SH scale ~2.97 units / ft.
  plug   : every point ahead of fwd PLUG_AT (10; LOD 0/1/2 have no body points between fwd -7 and 15) moves PLUG units
           (14 = 4.7 ft) forward: nose, cockpit, intake, LEX, nose gear (C4s patched); the body between the old
           rings at -9 and 20 stretches.  Length 147 -> 161 units (= 54.2 ft).
  wing   : the stock wing outline keeps its faces, its corners move:
           LEX tip (8/9, 42 -> 56) = strake apex, LEX root (12/13, 28 -> 42) = start of the 70 deg leading edge,
           old leading edge root (14/15, 20) -> (15/16, 34) on that line, old leading edge tip (50, -11) -> the CRANK
           (33, -16), old tip leading edge (50, -21) -> TIP_LE (48, -29) (outer leading edge ~45 deg), old flaperon
           outer hinge (40, -15) -> Q (36, -35), old flaperon outer trailing edge (40, -21) -> TIP_TE (48, -41).
           The upper / lower quads stay convex (Q is inboard of the line root - crank extended).  Old wing-tip rail
           faces and tip front caps are skipped.
  elevons: the flaperon parts (buf 8 / 10, f16_ctl hooks) move onto the new trailing edge: hinge (11, -34) - Q,
           trailing edge fwd -41, outer edge slanted Q - TIP_TE (no gap to the fixed tip panel).  f16_ctl XL=1 drives
           them with the stabilator channels (pitch + roll) and skips the stabilator faces.
  LOD 1  : plug + wing quad (16, 33) - TIP_LE - TIP_TE - (10, -41); stabilator faces skipped.
usage: f16_xl.py V.json MAP.json        (map for f15/apply.cjs)
       f16_xl.py --patch IN.SH OUT.SH V.json MAP.json   (skips, nose C4s, F2 box, UV refit; F16_8 offsets, after
                                                          apply / renorm)
UV refit (XL_UVFIT=1, default off): replace the UVs of textured faces whose corners moved (not just translated) by the
least-squares affine fit (face plane) of new position -> old UV.  Not needed: the fa_render CPU exception at 0x4d20e0
seen from one very close camera is the near-plane projection overflow (idiv) that stock F16 hits just as often
(3 of the same 80 random close cameras for both)."""
import json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))

PLUG_AT, PLUG = 10, int(os.environ.get('XL_PLUG', '14'))
CRANK = (33, -16)
TIP_LE = (48, -29)
TIP_TE = (48, -41)
Q = (36, -35)
HINGE_IN = -34                  # elevon hinge at the root (x 11 / 14)
TE = -41                        # trailing edge
INSIG = (-10, -13)              # wing insignia quads move with the wing (x, fwd)


def plug(p):
    x, f, u = p
    return (x, f + PLUG, u) if f > PLUG_AT else p


def wing0(p):
    """LOD 0 main buffer, after the plug; right side coordinates (left mapped by the caller)"""
    x, f, u = p
    M = {(14, 34, 0): (15, 34, 0), (14, 34, 2): (15, 34, 2), (15, 34, 1): (16, 34, 1),
         (50, -11, 0): CRANK + (0,), (50, -11, 2): CRANK + (2,), (50, -10, 1): (CRANK[0] + 1, CRANK[1] + 1, 1),
         (50, -21, 1): TIP_LE + (1,),
         (40, -15, 0): Q + (0,), (40, -15, 2): Q + (2,),
         (40, -21, 1): TIP_TE + (1,),
         (14, -12, 0): (14, HINGE_IN, 0), (14, -12, 2): (14, HINGE_IN, 2),
         (11, -12, 0): (11, HINGE_IN, 0), (11, -12, 2): (11, HINGE_IN, 2),
         (11, -21, 1): (12, TE, 1), (9, -21, 1): (9, -35, 1),   # root trailing edge / strake: 1 out and the
         # strake corner halfway, so the strake quads stay as wide as stock (sh_crashfix.metric, no new thin faces)
         }
    if (x, f, u) in M: return M[(x, f, u)]
    if u == 0 and (x, f) in ((33, 1), (27, -10), (37, -15), (43, -5)):      # insignia (right: lower surface)
        return (x + INSIG[0], f + INSIG[1], u)
    return p


LEFT_OWN = {(-11, -21, 1): (-12, -39, 1), (-9, -21, 1): (-9, -35, 1)}   # the left strake is not symmetric
LEFT_IN = {(-51, -10, 0): (-50, -11, 0), (-51, -10, 2): (-50, -11, 2), (-51, -9, 1): (-50, -10, 1),
           (-51, -21, 1): (-50, -21, 1), (-51, 1, 2): (-50, 1, 2), (-51, 1, 0): (-50, 1, 0)}


def map0(p):
    p = plug(tuple(p))
    if p[0] < 0:
        if p[2] == 2 and (p[0], p[1]) in ((-36, -15), (-42, -5), (-32, 1), (-26, -10)):   # insignia (left: upper)
            return (p[0] - INSIG[0], p[1] + INSIG[1], p[2])
        if p in LEFT_OWN: return LEFT_OWN[p]
        q = LEFT_IN.get(p, p); m = wing0((-q[0], q[1], q[2]))
        return p if m == (-q[0], q[1], q[2]) else (-m[0], m[1], m[2])
    return wing0(p)


def map_flap(p):
    """flaperon part vertices (absolute coordinates; buf 8 / 10 neutral, 9 / 11 never drawn)"""
    s = 1 if p[0] > 0 else -1; x, f, u = abs(p[0]), p[1], p[2]
    M = {(11, -12): (11, HINGE_IN), (14, -12): (14, HINGE_IN), (40, -15): Q, (11, -21): (11, TE), (40, -21): TIP_TE,
         (11, -20): (11, TE + 1), (40, -20): (TIP_TE[0], TE + 1)}
    nx, nf = M[(x, f)]
    return (s * nx, nf, u)


def map1(p):
    p = plug(tuple(p)); s = 1 if p[0] > 0 else -1; x, f, u = abs(p[0]), p[1], p[2]
    M = {(12, 33): (16, 33), (48, -9): TIP_LE, (49, -9): TIP_LE, (48, -23): TIP_TE, (49, -23): TIP_TE, (10, -23): (10, TE), (11, -7): (13, -7)}
    if (x, f) in M and u == 0:
        nx, nf = M[(x, f)]; return (s * nx, nf, u)
    return p


def main_map():
    J = json.load(open(sys.argv[1]))
    B = {b['id']: b for b in J['bufs']}
    out = {}; flap = 0
    for v in J['verts']:
        b = B[v['buf']]; p = tuple(v['p'])
        if b['lod'] == 0 and not b['sub']: q = map0(p)
        elif b['lod'] == 0 and b['id'] in (8, 9, 10, 11): q = map_flap(p); flap += 1
        elif b['lod'] == 0: q = p
        elif b['lod'] == 1: q = map1(p)
        else: q = plug(p)
        if q != p: out[v['id']] = list(q)
    json.dump(out, open(sys.argv[2], 'w')); print(len(out), 'vertices moved,', flap, 'elevon vertices')


# ---------------------------------------------------------------- byte patches (F16_8 offsets)
SKIP = [0x3fb5, 0x3fcc, 0x3fe3, 0x42ff, 0x4314,            # right wing-tip rail
        0x436e, 0x4385, 0x439c, 0x461f, 0x4634,            # left
        0x3ff9, 0x43b2,                                    # old tip front caps (as an outer leading edge cap they
        # were painted over the outer panel: pen.py +2,300 px; the open 2-unit wedge does not show in renders)
        0x6879, 0x688d, 0x61fc, 0x620e, 0x6221, 0x625b]    # LOD 1 stabilators
NOSE_C4 = (0x47fb, 0x484b, 0x4899)                          # nose gear leg / doors (fwd 33, 37, 20)


def patch():
    from sh_subdivide import pe_sections
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'f15'))
    from f15_ctl import parse_face
    src, dst = sys.argv[2:4]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for o in SKIP:
        f = parse_face(c, o); n = f['end'] - o; assert c[o] == 0xFC and n >= 3, hex(o)
        c[o:o + 3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3))
    for o in NOSE_C4:
        assert c[o] == 0xC4 and c[o + 1] == 0
        f = struct.unpack_from('<h', c, o + 6)[0]; assert f > PLUG_AT, (hex(o), f)
        struct.pack_into('<h', c, o + 6, f + PLUG)
    assert c[0xE] == 0xF2; yo = 0x12 + struct.unpack_from('<h', c, 0x10)[0] + 4
    box = list(struct.unpack_from('<6h', c, yo)); assert box[5] == 87, box
    box[5] += PLUG; struct.pack_into('<6h', c, yo, *box)
    nfit = refit_uv(c, sys.argv[4], sys.argv[5]) if os.environ.get('XL_UVFIT') == '1' else 0
    d[code['ro']:code['ro'] + code['vs']] = c
    open(dst, 'wb').write(d); print(dst, 'skips', len(SKIP), 'F2', box, 'UV refit', nfit)


def refit_uv(c, vj, mj):
    import numpy as np
    J = json.load(open(vj)); M = json.load(open(mj))
    P = {v['id']: v['p'] for v in J['verts']}
    n = 0
    for f in J['faces']:
        if not f['uv'] or f['o'] in SKIP: continue
        old = np.array([P[i] for i in f['vids']], float)
        new = np.array([M.get(str(i), P[i]) for i in f['vids']], float)
        if np.allclose(new - new[0], old - old[0]): continue
        N = np.zeros(3)
        for k in range(len(new)): N += np.cross(new[k], new[(k + 1) % len(new)])
        N /= np.linalg.norm(N); a = np.cross(N, [1, 0, 0] if abs(N[0]) < .9 else [0, 1, 0]); a /= np.linalg.norm(a)
        b = np.cross(N, a)
        X = np.c_[new @ a, new @ b, np.ones(len(new))]
        UV = np.array(f['uv'], float)
        A = np.linalg.lstsq(X, UV, rcond=None)[0]
        q = np.rint(X @ A).astype(int)
        small = f['fl'] & 0x100
        q = np.clip(q, 0, 255 if small else 65535)
        for k, (u, v) in enumerate(q):
            if small: c[f['uvAt'] + 2 * k] = u; c[f['uvAt'] + 2 * k + 1] = v
            else: struct.pack_into('<HH', c, f['uvAt'] + 4 * k, u, v)
        n += 1
    return n


if __name__ == '__main__':
    patch() if sys.argv[1] == '--patch' else main_map()
