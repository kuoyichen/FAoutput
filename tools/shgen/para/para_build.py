#!/usr/bin/env python3
"""PARA.SH: WWII paratrooper under an open canopy, the shape of PARA.JT (C-47 "weapon", Kuoyi 2026-12-31:
"讓他的武器是跳傘的飛行員（士兵）28位").

Container = factory SH/MK82.SH (header copied, only name / radius / extents / 78 box changed), CODE rewritten:
  82 vertices | 06 node on the plane up = TORSO_TOP (eye above: soldier then canopy, below: canopy then soldier) | 00 00
  soldier: legs+torso box, head box (back-face culled, flat lit colours)
  canopy: 8 gores in two rings + apex, 4 riser triangles to the shoulders; every canopy face twice (outer + inner
  winding) so it shows from below
Units: 10 per metre (FA convention, like TORP.SH); origin = the soldier's feet (FA explodes the projectile when its
origin reaches the ground, so the feet touch down).  T-5 canopy 28 ft (8.5 m) across, soldier 1.8 m.
usage: python3 para_build.py OUTDIR [VER]  -> OUTDIR/PARA_VER.SH + PARA.SH"""
import os, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections
from f14_nose import face_bytes

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
SOLID = 0x061                       # flat lit colour, back-face culled (FA culled 0x241 from behind too, fa_render)
C_GORE = (0x68, 0x6A)               # olive drab canopy gores (ramp 96-111)
C_RISER = 0x9C                      # dark grey suspension lines
C_UNI = 0x6C                        # uniform
C_HEAD = 0x6E                       # helmet
SKIRT_R, SKIRT_UP = 40, 48
MID_R, MID_UP = 30, 60
APEX_UP = 65
TORSO_TOP = 15


def box(V, x0, x1, f0, f1, u0, u1):
    """axis box, vertices (x, fwd, up); returns its 6 faces as index lists (outward winding fixed later)"""
    b = len(V)
    for u in (u0, u1):
        for f in (f0, f1):
            for x in (x0, x1):
                V.append((x, f, u))
    i = lambda xi, fi, ui: b + ui * 4 + fi * 2 + xi
    return [[i(0, 0, 0), i(1, 0, 0), i(1, 1, 0), i(0, 1, 0)],   # bottom
            [i(0, 0, 1), i(1, 0, 1), i(1, 1, 1), i(0, 1, 1)],   # top
            [i(0, 0, 0), i(1, 0, 0), i(1, 0, 1), i(0, 0, 1)],   # back (fwd f0)
            [i(0, 1, 0), i(1, 1, 0), i(1, 1, 1), i(0, 1, 1)],   # front
            [i(0, 0, 0), i(0, 1, 0), i(0, 1, 1), i(0, 0, 1)],   # left
            [i(1, 0, 0), i(1, 1, 0), i(1, 1, 1), i(1, 0, 1)]]   # right


def oriented(V, ids, centre):
    """FA: in (x, y, z) the sum of P x P points INTO the solid -> flip a face whose sum points away from the centre"""
    P = [V[i] for i in ids]
    n = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n[0] += p[1] * q[2] - p[2] * q[1]; n[1] += p[2] * q[0] - p[0] * q[2]; n[2] += p[0] * q[1] - p[1] * q[0]
    c = [sum(p[i] for p in P) / len(P) for i in range(3)]
    out = sum(n[i] * (c[i] - centre[i]) for i in range(3))
    return ids[::-1] if out > 0 else ids


def mesh():
    V = []
    soldier, head, canopy = [], [], []
    for q in box(V, -2, 2, -1, 2, 0, TORSO_TOP):                # legs + torso (pack on the back: fwd -1)
        soldier.append((SOLID, C_UNI, oriented(V, q, (0, 0.5, 7.5))))
    for q in box(V, -1, 1, -1, 1, TORSO_TOP, TORSO_TOP + 3):
        head.append((SOLID, C_HEAD, oriented(V, q, (0, 0, TORSO_TOP + 1.5))))
    N = 8
    sk, md = [], []
    for k in range(N):
        a = (k + 0.5) * 2 * math.pi / N
        V.append((round(SKIRT_R * math.cos(a)), round(SKIRT_R * math.sin(a)), SKIRT_UP)); sk.append(len(V) - 1)
        V.append((round(MID_R * math.cos(a)), round(MID_R * math.sin(a)), MID_UP)); md.append(len(V) - 1)
    V.append((0, 0, APEX_UP)); apex = len(V) - 1
    cc = (0, 0, SKIRT_UP - 30)                                   # canopy normals point up/out (lit from above)
    for k in range(N):
        j = (k + 1) % N
        canopy.append((SOLID, C_GORE[k & 1], oriented(V, [sk[k], sk[j], md[j], md[k]], cc)))
        canopy.append((SOLID, C_GORE[k & 1], oriented(V, [md[k], md[j], apex], cc)))
    sh = {(1, 1): (2, 1, 14), (-1, 1): (-2, 1, 14), (1, -1): (2, -1, 14), (-1, -1): (-2, -1, 14)}
    for k in (0, 2, 4, 6):                                       # 4 riser groups (two-sided thin triangles)
        p = V[sk[k]]
        s = (1 if p[0] > 0 else -1, 1 if p[1] > 0 else -1)
        V.append(sh[s]); a = len(V) - 1
        V.append((p[0] - 2 * s[0], p[1], p[2])); b = len(V) - 1
        canopy.append((SOLID, C_RISER, [sk[k], b, a]))
    return V, soldier, head, canopy


def build(outdir, ver):
    d0 = open(os.path.join(REPO, 'SH', 'MK82.SH'), 'rb').read()
    pe, opt, secs = pe_sections(d0)
    cs = next(s for s in secs if s['name'] == 'CODE')
    c0 = d0[cs['ro']:cs['ro'] + cs['vs']]
    hdr = bytearray(c0[:0x41])
    assert hdr[0x12:0x1d] == b'\x42\x00mk82.asm\x00' and hdr[0x33] == 0xC8 and hdr[0x3b] == 0xA6
    hdr[0x14:0x1c] = b'para.asm'
    R = 80
    struct.pack_into('<H', hdr, 4, R)
    struct.pack_into('<3H', hdr, 8, SKIRT_R, APEX_UP, SKIRT_R)       # extents x, up, fwd
    struct.pack_into('<3H', hdr, 0x2b, SKIRT_R, APEX_UP, SKIRT_R)    # 78 box half sizes
    trailer = c0[0xb75:0xb87]
    assert c0[0xb87:0xb90] == SIG

    V, SOL, HEAD, CAN = mesh()
    assert len(V) <= 255
    v82 = struct.pack('<BBHH', 0x82, 0, len(V), 0) + b''.join(struct.pack('<3h', *v) for v in V)
    fb = lambda L: b''.join(face_bytes(fl, col, ids, [V[i] for i in ids]) for fl, col, ids in L)
    A = fb(SOL) + fb(HEAD) + b'\x00\x00'          # soldier (head drawn after the body: seen from above or the side)
    B = fb(CAN) + fb([(fl, col, ids[::-1]) for fl, col, ids in CAN]) + b'\x00\x00'   # canopy outer + inner side
    c = bytearray(hdr)
    LOD = len(c)
    c += v82
    node = len(c)
    # 06 00 n1 d1 n2 d2 n3 d3 relA relB: value = n.(eye + d) in (x, up, fwd); >= 0 -> A then B
    a_off = node + 18 + 2
    b_off = a_off + len(A)
    c += struct.pack('<BB6h', 0x06, 0, 0, 0, 1, -TORSO_TOP, 0, 0)
    c += struct.pack('<hh', a_off - (node + 16), b_off - (node + 18))
    c += b'\x00\x00'
    assert len(c) == a_off
    c += A + B
    TR = len(c)
    c += trailer + SIG
    struct.pack_into('<h', c, 0x10, TR - 0x12)
    struct.pack_into('<h', c, 0x39, LOD - 0x3b)
    struct.pack_into('<h', c, 0x3d, LOD - 0x41)
    assert len(c) <= 0x1000, len(c)               # .reloc / $$DOSX keep their VAs (0x2000 / 0x3000)
    # rebuild the PE: CODE size changes, later sections move in the file only (MK82.SH has no relocations)
    falign = struct.unpack_from('<I', d0, pe + 24 + 36)[0]
    new_rs = (len(c) + falign - 1) // falign * falign
    out = bytearray(d0[:cs['ro']]) + c + b'\x00' * (new_rs - len(c))
    for s in sorted(secs, key=lambda s: s['ro']):
        if s['ro'] > cs['ro']:
            struct.pack_into('<I', out, s['hdr'] + 20, len(out))
            out += d0[s['ro']:s['ro'] + s['rs']]
    struct.pack_into('<I', out, cs['hdr'] + 8, len(c)); struct.pack_into('<I', out, cs['hdr'] + 16, new_rs)
    soc = struct.unpack_from('<I', out, pe + 24 + 4)[0]
    struct.pack_into('<I', out, pe + 24 + 4, soc + new_rs - cs['rs'])
    os.makedirs(outdir, exist_ok=True)
    for nm in (f'PARA_{ver}.SH', 'PARA.SH'):
        open(os.path.join(outdir, nm), 'wb').write(out)
    print('PARA', ver, len(out), 'bytes, verts', len(V), 'faces', len(SOL) + len(HEAD) + len(CAN))
    return bytes(out)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else '/tmp/para', sys.argv[2] if len(sys.argv) > 2 else '1')
