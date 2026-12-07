#!/usr/bin/env python3
"""F-35B three-bearing swivel nozzle (Kuoyi 2026-12-07: "the engine nozzle turns in three rings and can point
straight at the ground").

The F35A tail cone (fwd -41 bottom / -49 top .. exit disc at fwd -50, 10 textured faces + the exit disc) leaves the
painter tree and becomes one boxed object: a block at the CODE tail

    F0 x86 (angle from _PLvtAngle) -> C4 seg 1 -> 00 00

seg k (k = 1..3) is a closed ring band between the oblique sections ring[k-1] and ring[k] (the original opening
ring0 lerped to the exit ring3, so the cuts are slanted like the real 3BSM), with a cap at each end; each segment's
part ends with the nested C4 of the next one, so the three pitches add up.  Pivot of seg k = centre of ring[k-1];
positive C4 pitch lifts the forward edge, i.e. swings the exit down.

FA's VTOL nozzle angle: obj+0x1F6 = degrees << 8 (0 .. PT PLANE vecDown, negative = down, 0x451A26); the draw
global 0x580BA0 = that * 1000 / 1406 = degrees * 182 (0x4AB68D), which is what _PLvtAngle reads (V-22 uses it).
So each segment pitches by |_PLvtAngle| / 3 (at most 95 deg in total), whichever sign FA uses for down.

The fixed opening (ring0) gets a dark cap in the tree (EXTRA_FACES) so the turned nozzle never shows a hole.
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..')):
    if p not in sys.path: sys.path.insert(0, p)
from sh_subdivide import pe_sections, insert_blocks
from f35_imports import thunks
from f18g_growler import SIG

NOZ_SLOT = 480
# the F35A tail cone, (x, fwd, up), same angular order (bottom centre -> +x side -> top -> -x side)
RING0 = [(1, -41, -9), (6, -41, -9), (6, -43, -6), (6, -49, 0), (1, -49, 3), (-5, -49, 0), (-5, -44, -5), (-5, -41, -9)]
# F35B_1: the exit 3 aft of the A's (-50 -> -53) and the joint pivots 1 under the ring centres, so at 90 deg the
# mouth (centre up ~-11) hangs below the tail booms (up -6) instead of turning inside the body (A cone: up -8);
# pivots further down open wide wedges at the joints
EXIT_F = -53
PIV_DU = -1
RING3 = [(1, EXIT_F, -7), (3, EXIT_F, -6), (4, EXIT_F, -3), (3, EXIT_F, 0), (1, EXIT_F, 1), (-2, EXIT_F, 0), (-3, EXIT_F, -3), (-2, EXIT_F, -6)]
NSEG = 3
MAX_DEG = 95                          # F-35B 3BSM: 0 .. 95 deg
CAP_COL = 158                         # dark nozzle grey (the fixed cap inside the opening)
JOINT_COL = 157                       # segment end caps: the band's metal grey (band texture is mostly 156)
# band texture (_F35A.PIC strip u 0..50, v 49..76): u per ring index, lower half and upper half (v reversed there)
U_LO = {6: 50, 7: 38, 0: 26, 1: 12, 2: 0}
U_HI = {2: 50, 3: 38, 4: 26, 5: 12, 6: 0}
V_FRONT, V_REAR = 49, 76
EXIT_UV = [(221, 2), (233, 4), (238, 15), (235, 29), (224, 34), (213, 31), (207, 18), (210, 7)]   # RING3 order
AT = {}


def rings():
    R0, R3 = np.array(RING0, float), np.array(RING3, float)
    return [np.round(R0 + (R3 - R0) * k / NSEG).astype(int) for k in range(NSEG + 1)]


# F35B_3 (Kuoyi on F35B_2: see-through faces around the nozzle): with the pivots under the ring centres every
# segment's lower front swung INTO the part ahead of it (seg 1 into the fixed body behind cap0), so FA drew those
# hidden slivers over the nearer faces.  Pivots on the bottom point of each joint ring: a joint only opens (a wedge
# at the top, closed by the segment caps), nothing ever pokes into the part ahead.  Exit at 90 deg: up -11.6 -> -17.6.
PIV_BOTTOM = False   # tried in F35B_3: the open wedges let the sky show through from the side
# F35B_3: TUBE = one continuous bent tube.  FA transforms every 82 vertex into eye space as it loads it (FA.EXE
# 0x4D1E5C: transform, store at 0x515F90 + slot * 8), so a face in a nested C4 part may use the vertex slots its
# parent loaded.  Segment k loads only its rear ring; its band triangles run from the parent's ring (segment k-1's
# slots; for segment 1 the body's own RING0 vertices) to that ring: no joint gap, no overlap, no caps.  The band
# triangles change their slope with the angle, so their stored normals (back-face test) are the half-angle ones.
TUBE = True
RING0_SLOTS = []


def pivots():
    if PIV_BOTTOM: return [tuple(int(v) for v in rings()[k][0]) for k in range(NSEG)]
    return [tuple(int(round(v)) + (PIV_DU if m == 2 else 0) for m, v in enumerate(rings()[k].mean(0))) for k in range(NSEG)]


def is_noz(F):
    P = F['P']
    if not all(q[1] <= -41 and q[1] >= -50 and abs(q[0] - 0.5) <= 6 and q[2] >= -9.5 for q in P): return False
    col = F['col'] & 0xFF
    return (F['fl'] & 4) and col in (0, 158)


def plan(faces):
    repl = {}
    n = 0
    for F in faces:
        if is_noz(F):
            repl[(F['o'], tuple(map(tuple, F['P'])))] = []; n += 1
    assert n == 11, n
    at = {}
    for F in faces:
        if is_noz(F):
            for q, i in zip(F['P'], F['idx']): at[tuple(q)] = i
    RING0_SLOTS[:] = [at[tuple(q)] for q in RING0]
    assert all(i < 316 for i in RING0_SLOTS), RING0_SLOTS      # main-LOD slots, loaded before any part
    return repl


def hook(repl):
    def h(F):
        if F is None: return None
        return repl.get((F['o'], tuple(map(tuple, F['P']))), F)
    return h


def cap0():
    """fixed dark cap over the opening (EXTRA_FACES entry, outward = aft)"""
    return ([tuple(int(v) for v in q) for q in RING0], CAP_COL, 0x661, (0, -1, 0))


def _wind(P, out):
    """order P so that sum P x P (x, fwd, up) points INWARD (FA's convention; F35A faces checked)"""
    s = np.zeros(3)
    for k in range(len(P)): s += np.cross(np.array(P[k], float), np.array(P[(k + 1) % len(P)], float))
    return P if np.dot(s, out) < 0 else P[::-1]


def seg_faces(k):
    """faces of segment k (1..NSEG) in model coords: [(points (x, fwd, up), col, fl, outward normal, uv or None)]"""
    R = rings(); a, b = R[k - 1], R[k]
    cen = (a.mean(0) + b.mean(0)) / 2
    va = V_FRONT + (V_REAR - V_FRONT) * (k - 1) / NSEG; vb = V_FRONT + (V_REAR - V_FRONT) * k / NSEG
    out = []
    for i in range(8):
        j = (i + 1) % 8
        P = [tuple(a[i]), tuple(b[i]), tuple(b[j]), tuple(a[j])]
        Q = np.array(P, float)
        n = np.cross(Q[1] - Q[0], Q[3] - Q[0]); n = n / (np.linalg.norm(n) or 1)
        if np.dot(n, Q.mean(0) - cen) < 0: n = -n
        upper = i in (2, 3, 4, 5)
        U = U_HI if upper else U_LO
        if upper: fa, fb = V_REAR + V_FRONT - va, V_REAR + V_FRONT - vb
        else: fa, fb = va, vb
        uv = {tuple(a[i]): (U[i], fa), tuple(b[i]): (U[i], fb), tuple(b[j]): (U[j], fb), tuple(a[j]): (U[j], fa)}
        P2 = _wind(P, n)
        if len(set(P2)) < 4:
            P2 = [q for m, q in enumerate(P2) if q not in P2[:m]]
            if len(P2) < 3: continue
        out.append((P2, 158, 0x64c, n, [tuple(int(round(t)) for t in uv[q]) for q in P2]))
    for ring, sgn in ((a, 1), (b, -1)):              # end caps: front faces forward (+fwd side of the band)
        axis = b.mean(0) - a.mean(0); axis /= np.linalg.norm(axis)
        n = np.cross(ring[2] - ring[6], ring[4] - ring[0]).astype(float); n /= np.linalg.norm(n)
        if np.dot(n, axis) * sgn > 0: n = -n            # outward = away from the band
        if k == 1 and sgn == 1 and not PIV_BOTTOM: continue    # seg 1's front = the fixed cap0 in the tree (it drew over it)
        P = _wind([tuple(q) for q in ring], n)
        if k == NSEG and sgn == -1:                     # exit disc with the glowing nozzle texture
            uvd = {tuple(q): uv for q, uv in zip(RING3, EXIT_UV)}
            out.append((P, 0, 0x644, n, [uvd[q] for q in P]))
        else:
            out.append((P, JOINT_COL, 0x661, n, None))
    return out


def part_bytes(hdr, faces, pivot, slot):
    """(head, bands): head = range header + 82 + the end caps, bands = the ring band faces.  F35B_1: the next
    segment's C4 goes between the two, so every cap (inside the tube at 0 deg) is drawn before any band covers
    it (the tube is convex at 0 deg, so the band order does not matter); each segment loads its own slots, as
    the bands are drawn after the nested segments have loaded theirs"""
    pts = []
    for P, *_ in faces:
        for q in P:
            if q not in pts: pts.append(q)
    loc = lambda q: (q[0] - pivot[0], q[1] - pivot[1], q[2] - pivot[2])      # (x, fwd, up), integer pivot
    head = bytearray(hdr) + struct.pack('<BBHH', 0x82, 0, len(pts), slot * 8)
    head += b''.join(struct.pack('<hhh', *loc(q)) for q in pts)
    bands = bytearray()
    for P, col, fl, n, uv in faces:
        nn = [max(-32767, min(32767, int(round(32767 * t)))) for t in (n[0], n[2], n[1])]   # (x, up, fwd)
        px, pf, pu = loc(P[0])
        b = b'\xFC' + struct.pack('<HH', fl, col) + struct.pack('<hhh', *nn) + struct.pack('<bbb', px, pu, pf)
        b += bytes([len(P)]) + b''.join(struct.pack('<H', slot + pts.index(q)) for q in P)
        if fl & 4: b += b''.join(struct.pack('<HH', *t) for t in uv)
        if fl == 0x64c: bands += b
        else: head += b
    return bytes(head), bytes(bands)


def tube_parts(hdr):
    """F35B_3: per segment k (1..NSEG): (head, tail_bytes) where head = HDR + 82 of ring k (own slots) and
    tail_bytes = band triangles (+ the exit disc on the last one).  Local frame of segment k = model - pivot k."""
    R = rings(); piv = pivots(); out = []
    amid = math.radians(MAX_DEG) / NSEG / 2
    for k in range(1, NSEG + 1):
        pv = piv[k - 1]; slot = NOZ_SLOT + 20 * (k - 1)
        own = [tuple(int(v) for v in q) for q in R[k]]
        loc = lambda q: (q[0] - pv[0], q[1] - pv[1], q[2] - pv[2])       # (x, fwd, up)
        head = bytearray(hdr) + struct.pack('<BBHH', 0x82, 0, len(own), slot * 8)
        head += b''.join(struct.pack('<hhh', *loc(q)) for q in own)
        A_sl = list(RING0_SLOTS) if k == 1 else [NOZ_SLOT + 20 * (k - 2) + i for i in range(8)]
        B_sl = [slot + i for i in range(8)]
        A_mid = [np.array(loc(_rot(tuple(float(v) for v in q), pv, -amid)), float) for q in R[k - 1]]
        B_loc = [np.array(loc(q), float) for q in own]
        cen = (np.mean(A_mid, 0) + np.mean(B_loc, 0)) / 2
        va = V_FRONT + (V_REAR - V_FRONT) * (k - 1) / NSEG; vb = V_FRONT + (V_REAR - V_FRONT) * k / NSEG
        body = bytearray()
        for i in range(8):
            j = (i + 1) % 8
            upper = i in (2, 3, 4, 5)
            U = U_HI if upper else U_LO
            fa, fb = (V_REAR + V_FRONT - va, V_REAR + V_FRONT - vb) if upper else (va, vb)
            fa, fb = int(round(fa)), int(round(fb))
            uvA = {i: (U[i], fa), j: (U[j], fa)}; uvB = {i: (U[i], fb), j: (U[j], fb)}
            for tri in ((('A', i), ('B', i), ('B', j)), (('A', i), ('B', j), ('A', j))):
                P = [A_mid[m] if w == 'A' else B_loc[m] for w, m in tri]
                n = np.cross(P[1] - P[0], P[2] - P[0])
                if np.linalg.norm(n) < 1e-6: continue
                n /= np.linalg.norm(n)
                if np.dot(n, np.mean(P, 0) - cen) < 0: n = -n
                s_ = np.zeros(3)
                for m in range(3): s_ += np.cross(P[m], P[(m + 1) % 3])
                if np.dot(s_, n) > 0: tri = tri[::-1]                     # FA: sum P x P points inward
                ownv = next(m for w, m in tri if w == 'B')
                pt = [int(v) for v in B_loc[ownv]]                        # a corner fixed in this frame
                nn = [max(-32767, min(32767, int(round(32767 * t)))) for t in (n[0], n[2], n[1])]
                b = b'\xFC' + struct.pack('<HH', 0x64c, 158) + struct.pack('<hhh', *nn) + struct.pack('<bbb', pt[0], pt[2], pt[1])
                b += bytes([3]) + b''.join(struct.pack('<H', A_sl[m] if w == 'A' else B_sl[m]) for w, m in tri)
                b += b''.join(struct.pack('<HH', *(uvA if w == 'A' else uvB)[m]) for w, m in tri)
                body += b
        if k == NSEG:                                                     # exit disc (glowing texture)
            ring = [tuple(q) for q in own]
            n = np.cross(np.array(ring[2]) - np.array(ring[6]), np.array(ring[4]) - np.array(ring[0])).astype(float)
            n /= np.linalg.norm(n)
            axis = R[k].mean(0) - R[k - 1].mean(0)
            if np.dot(n, axis) < 0: n = -n                                 # outward = aft
            P = _wind(ring, n)
            uvd = {tuple(q): uv for q, uv in zip(RING3, EXIT_UV)}
            nn = [max(-32767, min(32767, int(round(32767 * t)))) for t in (n[0], n[2], n[1])]
            px, pf, pu = loc(P[0])
            b = b'\xFC' + struct.pack('<HH', 0x644, 0) + struct.pack('<hhh', *nn) + struct.pack('<bbb', px, pu, pf)
            b += bytes([len(P)]) + b''.join(struct.pack('<H', slot + own.index(q)) for q in P)
            b += b''.join(struct.pack('<HH', *uvd[q]) for q in P)
            body += b
        # joint plane (ring k, fixed in this frame): normal toward this segment (forward), d = -point
        jn = None
        if k < NSEG:
            r = [np.array(q, float) for q in own]
            jn = np.cross(r[2] - r[6], r[4] - r[0]); jn /= np.linalg.norm(jn)
            if jn[1] < 0: jn = -jn                                         # (x, fwd, up): forward
            jn = (jn, loc(own[0]))
        out.append((bytes(head), bytes(body), jn))
    return out


def _x86(ks, at_va, c4s_va, cont_va, vt_va, tk_va, flame=None):
    """F0: a = min(|_PLvtAngle|, MAX) / 3 (|.|: the PTs give vecUp 0, so either sign means down) -> pitch (+0xA) of the three C4s; continue at cont_va"""
    mx = int(MAX_DEG * 65536 / 360)
    fl_src = fl_c4 = ''
    if flame:                     # F35B_2: flame chain pitches + eye-side node plane row (nu, du, nf, df) per degree
        fc4, node_va, tbl_va = flame
        fl_src = f"""
        mov edx, eax
        imul edx, edx, 360
        add edx, 32768
        shr edx, 16
        lea esi, [ebx + edx * 8 + {tbl_va} - nx_va]
        mov ecx, dword ptr [esi]
        mov dword ptr [ebx + {node_va + 6} - nx_va], ecx
        mov ecx, dword ptr [esi + 4]
        mov dword ptr [ebx + {node_va + 10} - nx_va], ecx"""
        fl_c4 = "\n".join(f"mov word ptr [ebx + {v + 10} - nx_va], ax" for v in fc4)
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
        {fl_src}
        cdq
        mov ecx, {NSEG}
        idiv ecx
        mov word ptr [ebx + {c4s_va[0] + 10} - nx_va], ax
        mov word ptr [ebx + {c4s_va[1] + 10} - nx_va], ax
        mov word ptr [ebx + {c4s_va[2] + 10} - nx_va], ax
        {fl_c4}
        popad
        popfd
        push 0x7fffff01
        push 0x7fffff02
        ret
    """
    nx_off = None
    for _ in range(3):
        s = src.replace('nx_va', str(at_va + 2 + (nx_off or 0)))
        enc = bytes(ks.asm(s, at_va + 2)[0])
        new = enc.find(b'\xe8\x00\x00\x00\x00') + 5
        if new == nx_off: break
        nx_off = new
    s = src.replace('nx_va', str(at_va + 2 + nx_off))
    enc = bytes(ks.asm(s, at_va + 2)[0])
    assert enc.count(b'\x68\x01\xff\xff\x7f') == 1 and enc.count(b'\x68\x02\xff\xff\x7f') == 1
    enc = enc.replace(b'\x68\x01\xff\xff\x7f', b'\x68' + struct.pack('<I', cont_va)).replace(b'\x68\x02\xff\xff\x7f', b'\x68' + struct.pack('<I', tk_va))
    vt = struct.pack('<I', vt_va); assert enc.count(vt) == 1
    return b'\xf0\x00' + enc, [2 + enc.find(vt), 2 + enc.find(b'\x68' + struct.pack('<I', cont_va)) + 1,
                               2 + enc.find(b'\x68' + struct.pack('<I', tk_va)) + 1]


def _rot(p, piv, ang):
    """model point p (x, fwd, up) turned by the C4 pitch ang (rad) about the x axis through piv: + lifts the
    forward edge, so a point aft of the pivot goes down"""
    f, u = p[1] - piv[1], p[2] - piv[2]
    c, s = math.cos(ang), math.sin(ang)
    return (p[0], piv[1] + f * c - u * s, piv[2] + f * s + u * c)


def swept_box():
    R = rings(); piv = pivots()
    pts = []
    for deg in range(0, int(os.environ.get("F35_NOZBOX", MAX_DEG)) + 1, 5):
        a = math.radians(deg) / NSEG
        for k in range(1, NSEG + 1):
            for q in list(R[k - 1]) + list(R[k]):
                p = tuple(float(v) for v in q)
                for m in range(k - 1, -1, -1): p = _rot(p, piv[m], a)
                pts.append(p)
    P = np.array(pts)
    return tuple(P.min(0) - 0.5), tuple(P.max(0) + 0.5)


def flame_table(fup, exit_f):
    """per whole degree 0..MAX_DEG: the flame root node's plane through the turned exit centre, normal along the
    flame axis (nu, du, nf, df as in the 06 node: n = 16384 * axis, d = -point; 0 deg = the F35A's (0, 0, -16384,
    -NOZ))"""
    piv = pivots(); out = b''
    for deg in range(MAX_DEG + 2):
        a = math.radians(deg) / NSEG
        p = (0.0, float(exit_f), float(fup))
        for m in range(NSEG - 1, -1, -1): p = _rot(p, piv[m], a)
        t = math.radians(deg)
        out += struct.pack('<4h', int(round(-16384 * math.sin(t))), int(round(-p[2])), int(round(-16384 * math.cos(t))), int(round(-p[1])))
    return out


def add_noz(d, log=print, flame=None):
    """flame = (chain C4 offsets, node offset, flame up, flame start fwd) from f35_bay_ab (F35B_2)"""
    import keystone
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    va = code['va']
    tail = bytes(c).find(SIG)
    T = thunks(bytes(d))
    vt_t, tk_t = T['_PLvtAngle'], T['do_start_interp']
    hc = next(t for t in (i + 16 + struct.unpack_from('<h', c, i + 14)[0] for i in range(len(c) - 16)
                          if c[i] == 0xC4 and c[i + 1] == 0) if 6 <= t < len(c) - 2 and c[t] == 0x82 and c[t + 1] == 0)
    HDR = bytes(c[hc - 6:hc])
    R = rings(); piv = pivots()

    PB = [part_bytes(HDR, seg_faces(k), piv[k - 1], NOZ_SLOT + 20 * (k - 1)) for k in range(1, NSEG + 1)]

    def c4(target, here, pos3):                          # pos3 (x, fwd, up) -> C4 order x, up, fwd
        return struct.pack('<BB6h', 0xC4, 0, pos3[0], pos3[2], pos3[1], 0, 0, 0) + struct.pack('<h', target - (here + 16))

    def layout(L_guess):
        # block: F0 x86 | C4_1 | 00 00 | head1 C4_2 bands1 1E | head2 C4_3 bands2 1E | head3 bands3 1E
        n = 0
        for _ in range(4):
            c4_at = [tail + n]; p_at = []; off = tail + n + 16 + 2
            for k in range(NSEG):
                head, bands = PB[k]
                p_at.append(off + len(HDR))
                off += len(head)
                if k < NSEG - 1: c4_at.append(off); off += 16
                off += len(bands) + 1
            tbl_at = off + off % 2
            fl = ([va + a for a in flame[0]], va + flame[1], va + tbl_at) if flame else None
            f0, rel_x = _x86(ks, va + tail, [va + a for a in c4_at], va + tail + n, va + vt_t + L_guess, va + tk_t + L_guess, fl)
            if len(f0) == n: break
            n = len(f0)
        blk = bytearray(f0)
        blk += c4(p_at[0], tail + len(blk), piv[0]) + b'\x00\x00'
        for k in range(NSEG):
            head, bands = PB[k]
            blk += head
            if k < NSEG - 1:
                blk += c4(p_at[k + 1], tail + len(blk), tuple(piv[k + 1][m] - piv[k][m] for m in range(3)))
            blk += bands + b'\x1e'
        if flame:
            blk += b'\x00' * (tbl_at - tail - len(blk)); blk += flame_table(flame[2], flame[3])
        return bytes(blk), rel_x, c4_at, p_at
    if TUBE:
        TP = tube_parts(HDR)

        def node(at, jn, a, b_):
            n, p = jn                                                     # n (x, fwd, up), p (x, fwd, up)
            nx, nf, nu = (int(round(16384 * v)) for v in n)
            return struct.pack('<BB6h', 0x06, 0, nx, -p[0], nu, -p[2], nf, -p[1]) + struct.pack('<hh', a - (at + 16), b_ - (at + 18))

        def layout(L_guess):
            # F0 | C4_1 00 00 | seg k: head [node 1E | A: C4_k+1 1E | B: bands 1E]  (last: head bands 1E)
            n = 0
            for _ in range(4):
                c4_at = [tail + n]; p_at = []; off = tail + n + 16 + 2; nd = []
                for k in range(NSEG):
                    head, body, jn = TP[k]
                    p_at.append(off + len(HDR)); off += len(head)
                    if k < NSEG - 1:
                        nd.append(off); off += 18 + 1
                        c4_at.append(off); off += 16 + 1
                        off += len(body) + 1
                    else:
                        off += len(body) + 1
                tbl_at = off + off % 2
                fl = ([va + a for a in flame[0]], va + flame[1], va + tbl_at) if flame else None
                f0, rel_x = _x86(ks, va + tail, [va + a for a in c4_at], va + tail + n, va + vt_t + L_guess, va + tk_t + L_guess, fl)
                if len(f0) == n: break
                n = len(f0)
            blk = bytearray(f0)
            blk += c4(p_at[0], tail + len(blk), piv[0]) + b'\x00\x00'
            for k in range(NSEG):
                head, body, jn = TP[k]
                blk += head
                if k < NSEG - 1:
                    here = tail + len(blk); a_at = here + 19; b_at = a_at + 17
                    blk += node(here, jn, a_at, b_at) + b'\x1e'
                    blk += c4(p_at[k + 1], tail + len(blk), tuple(piv[k + 1][m] - piv[k][m] for m in range(3))) + b'\x1e'
                    blk += body + b'\x1e'
                else:
                    blk += body + b'\x1e'
            if flame:
                blk += b'\x00' * (tbl_at - tail - len(blk)); blk += flame_table(flame[2], flame[3])
            return bytes(blk), rel_x, c4_at, p_at
    blk, rel, c4_at, p_at = layout(0)
    L = len(blk) + len(blk) % 2
    blk, rel, c4_at, p_at = layout(L)
    blk = blk + b'\x00' * (L - len(blk))
    assert len(blk) == L
    for k in range(NSEG): assert blk[c4_at[k] - tail] == 0xC4, (k, [hex(a - tail) for a in c4_at], blk[c4_at[k] - tail - 4:c4_at[k] - tail + 4].hex())
    for r in rel:
        v = struct.unpack_from('<I', blk, r)[0]
        assert va <= v < va + len(c) + L, hex(v)
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), rel)
    AT['noz'] = tail
    lo, hi = swept_box()
    log(f'noz: {L} bytes at {tail:#x}, pivots {piv}, box {tuple(round(v,1) for v in lo)}..{tuple(round(v,1) for v in hi)}')
    return out, {('call', tail): (lo, hi)}
