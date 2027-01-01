#!/usr/bin/env python3
"""A-7 Corsair II parked wing fold (Kuoyi 2026-12-26: "折翼 ... 最外側派龍剛好切齊折翼點"), from the A-6A fold
(a6a_fold.py, itself from f18_wing_fold.py); run AFTER a7_stores.py (it enters through the stores' root hook), then
stable_part/fold_static.py (static spread / folded poses) and a7_lodsel.py.

The stock A7 wing is already split there: the outer panel (faces 0xc95..0xdca, wingtip lines) starts at x 33 (front)
/ 34 (rear), right outboard of the outer pylon (hp7 x 31, pylon x 31..32).  Hinge |x| = H = 34 parallel to the
centreline at the top surface (UH 4): nothing of the inner wing is clipped, the 33..34 front sliver of the panel stays
in place, and the panel part reaches OVERLAP 1 inboard (x 33, hides the C4 rounding seam).  Fold FOLD_DEG (C4 roll).
The stock flap subs (_PLleftFlap / _PLrightFlap F0s) reach x 34: flap-up subs 0x3939 / 0x3a40 give their outboard
1-unit sliver to the panel, flap-down subs 0x38ab / 0x39b2 keep theirs in place (dropped from the panel).
Parked = gear down, |speed| < 1 ft/s, height over the surface <= AGL_MAX, afterburner off (A-7: no afterburner).
Usage: python3 a7_fold.py in.SH out.SH [--folded]
"""
import math, os, struct, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from sh_subdivide import pe_sections, parse_face, insert_blocks, main_lod
from f18g_growler import grow_vas
from f18_stores import find_thunk
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
H = int(os.environ.get('A7_H', 34))   # hinge |x| (outer panel root x 33/34, outer pylon x 31..32)
UH = 4                   # hinge height (wing top surface at the hinge, up ~4)
FOLD_DEG = float(os.environ.get('A7_FOLD', 100))   # A-7 photos: outer panels just past vertical
FOLD = round(FOLD_DEG * 65536 / 360)
AGL_MAX = 28 * 256       # A7 bbox ymin -25 + 3
FOLD_MS = 4000
UNF_MS = 3000
HSLOT = 430              # hinge vertices: A7 slots 419..479 are free (main 0..284, subs 285..418, parts 580+)
OVERLAP = 1              # panel faces start this far inboard of the hinge: FA places C4 parts to whole units
                         # (eye fraction dropped), so an exact joint shows a 1-unit seam on one side (F18-21)
PSLOT = 700              # panel part vertices
MAIN_END = 0x39e5        # end of the main LOD body bytecode (first part buffer); set per file by layout()
ROOT_HOOK = 0xe15        # `12 00 rel -> BODY; 38 -> 0xe27; 1E..` (f18_stores.py hook of the main root); layout()
MAIN_AT = 0x80           # main-LOD vertex buffer (82 00 n 0); F18C/E/T have it at 0x81; layout()
TIP_FIXED = None         # (CODE offset of a part's 82, (x>0, up, fwd)): fixed store on each wingtip, folds with the panel
TIP_ST = None             # no wingtip station on the A-6
FLAP_UP = (0x3939, 0x3a40)       # sub 82 offsets (stock A7 layout, unchanged by gear / stores)
FLAP_DN = (0x38ab, 0x39b2)
TIP_CLOSED, TIP_OPEN = (), ()
ALT_UP = None            # model up of the wingtip chord: the open brake panels are ordered by it (06 node)
ALT = None               # (CODE offset of the stock F0 test `F0 00 66 83 3D addr32 imm8` of the OPEN sub, open value):
                         # A6_6 wingtip speed brakes - the panel parts keep both the closed (kind 'tc') and the open
                         # (kind 'to') brake faces and pick one with the same test (TIP_* lists then unused)
SUB_KIND = {**{a: 'up' for a in FLAP_UP}, **{a: 'dn' for a in FLAP_DN}, **{a: 'up' for a in TIP_CLOSED}, **{a: 'dn' for a in TIP_OPEN}}


def layout(c):
    """Find MAIN_AT, MAIN_END and ROOT_HOOK in this file (every F/A-18 variant has its own offsets)."""
    global MAIN_AT, MAIN_END, ROOT_HOOK
    L = main_lod(c)
    MAIN_AT, MAIN_END = L[0][0], L[1][0]
    r = L[0][3]
    while c[r] == 0xF6: r += 7
    ROOT_HOOK = r


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def main_faces(c):
    """Main-LOD vertex buffer (slot 0) and every FC face of the main body (linear walk, parse_face validates), plus
    the faces of the flap / wingtip subs (their own 82 buffers, world coordinates).  V: slot -> (x, fwd, up);
    each face gets 'kind': 'main', 'up' (into the panel) or 'dn' (outboard piece dropped)."""
    n = struct.unpack_from('<H', c, MAIN_AT + 2)[0]
    V = {k: struct.unpack_from('<hhh', c, MAIN_AT + 6 + 6 * k) for k in range(n)}     # (x, fwd, up)
    faces = []
    p = MAIN_AT + 6 + 6 * n
    while p < MAIN_END:
        if c[p] == 0xFC:
            f = parse_face(c, p)
            if f and f['fl'] < 0x800 and len(set(f['idx'])) == len(f['idx']) >= 3 and all(i < n for i in f['idx']) and f['end'] <= MAIN_END:
                f['kind'] = 'main'; faces.append(f); p = f['end']; continue
        p += 1
    for a, kind in SUB_KIND.items():
        assert c[a] == 0x82 and c[a + 1] == 0, hex(a)
        m, t = struct.unpack_from('<HH', c, a + 2)
        for k in range(m): V[t // 8 + k] = struct.unpack_from('<hhh', c, a + 6 + 6 * k)
        q = a + 6 + 6 * m
        while c[q] == 0xF6: q += 7
        while c[q] == 0xFC:
            f = parse_face(c, q); assert f, hex(q)
            f['kind'] = kind; faces.append(f); q = f['end']
        assert c[q] == 0x1E, hex(q)
    return V, faces


def clip(P, s, H=None):
    if H is None: H = globals()['H']
    """P: [(xyz, uv, idx)], s = +1 / -1 side.  Returns (inner, outer) polygons; cut points are on x = s*H, rounded
    (idx None)."""
    inner, outer = [], []
    k = len(P)
    for i in range(k):
        a, b = P[i], P[(i + 1) % k]
        ia, ib = s * a[0][0] <= H, s * b[0][0] <= H
        (inner if ia else outer).append(a)
        if ia != ib:
            t = (H - s * a[0][0]) / (s * b[0][0] - s * a[0][0])
            q = (s * H, round(a[0][1] + t * (b[0][1] - a[0][1])), round(a[0][2] + t * (b[0][2] - a[0][2])))
            uv = tuple(round(a[1][j] + t * (b[1][j] - a[1][j])) for j in range(2))
            inner.append((q, uv, None)); outer.append((q, uv, None))
    dedup = lambda L: [L[i] for i in range(len(L)) if L[i][0] != L[i - 1][0]]
    return dedup(inner), dedup(outer)


AIL_H = {+1: ((34, -19), (57, -21)), -1: ((33, -19), (57, -21))}   # aileron hinge line in plan (|x|, fwd): stock vertices
# at the root / tip (the stock left panel root is at x -33, the right one at 34 / 33)


def ail_split(poly, s):
    """Split a panel polygon along the aileron hinge line (a7_ctl.py moves the aileron = the part aft of it).  The
    stock panel faces have both hinge points as corners, so a crossing face is cut along its own diagonal."""
    (x1, f1), (x2, f2) = AIL_H[s]
    dist = lambda q: (s * q[0] - x1) * (f2 - f1) - (q[1] - f1) * (x2 - x1)    # > 0 = aft of the line (x > 0 side)
    ds = [dist(q) for q, uv, i in poly]
    if max(s * q[0] for q, uv, i in poly) <= x1: return [poly]      # overlap slivers inboard of the panel root
    if all(d >= -1e-6 for d in ds) or all(d <= 1e-6 for d in ds): return [poly]
    on = [k for k, d in enumerate(ds) if abs(d) <= 1e-6]
    assert len(on) == 2, ('aileron hinge crosses a panel face away from its corners', poly)
    a, b = on
    return [poly[a:b + 1], poly[b:] + poly[:a + 1]]


def zero_area(P):
    import numpy as np
    P = [np.array(q, float) for q in P]
    a = sum((np.cross(P[k] - P[0], P[k + 1] - P[0]) for k in range(1, len(P) - 1)), np.zeros(3))
    return float(np.linalg.norm(a)) < 1e-6


def face_bytes(f, idx, uv, wide):
    fl = f['fl'] | 0x400 if wide else f['fl'] & ~0x400
    if f['uv'] is None: uv = []                                       # untextured face
    u8 = fl & 0x100 and all(0 <= v <= 255 for t in uv for v in t)    # u8 UV faces stay u8 when they still fit
    if not u8: fl &= ~0x100
    b = bytearray([0xFC]) + struct.pack('<HH', fl, f['col']) + f['head'][4:]
    b += bytes([len(idx)])
    b += b''.join(struct.pack('<H', i) for i in idx) if wide else bytes(idx)
    b += b''.join(struct.pack('<BB' if u8 else '<HH', *t) for t in uv)
    return b


def fold_x86(nx_rel_tbl, nx_rel_r, nx_rel_l):
    """F0 body after `push contVA` (first instruction, so viewers that follow the first push still work).
    ebx = VA of label nx; table / C4 roll fields addressed relative to it."""
    return f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        xor edi, edi
        xor eax, eax
        mov ecx, dword ptr [0x51ce26]
        test ecx, ecx
        jle done
        movzx edx, word ptr [0x580bec]
        cmp cx, dx
        jne done
        mov esi, dword ptr [edx*4 + 0x553848]
        test esi, esi
        je done
        cmp byte ptr [esi], 4
        jne done
        mov ecx, edx
        test byte ptr [esi + 0x16f], 0x40
        jz notp
        mov edx, dword ptr [esi + 0x34]
        add edx, 0xff
        cmp edx, 0x1fe
        ja notp
        mov edx, dword ptr [esi + 0x15]
        sub edx, dword ptr [esi + 0x2f]
        cmp edx, {AGL_MAX}
        jg notp
        mov edi, 1024
    notp:
        test byte ptr [esi + 0x16f], 0x20
        jz noab
        xor edi, edi
    noab:
        mov eax, ecx
        and eax, 15
        lea edx, [ebx + eax*8 + {nx_rel_tbl}]
        push edx
        push ecx
        call dword ptr [0x593758]
        pop ecx
        pop edx
        cmp word ptr [edx], cx
        jne snap
        mov esi, eax
        sub esi, dword ptr [edx + 4]
        cmp esi, 1000
        ja snap
        mov dword ptr [edx + 4], eax
        movzx eax, word ptr [edx + 2]
        cmp eax, edi
        jl up
        imul esi, esi, {round(1024 * 1024 / UNF_MS)}
        shr esi, 10
        sub eax, esi
        cmp eax, edi
        jge store
        mov eax, edi
        jmp store
    up:
        imul esi, esi, {round(1024 * 1024 / FOLD_MS)}
        shr esi, 10
        add eax, esi
        cmp eax, edi
        jle store
        mov eax, edi
        jmp store
    snap:
        mov word ptr [edx], cx
        mov dword ptr [edx + 4], eax
        mov eax, edi
    store:
        mov word ptr [edx + 2], ax
        imul eax, eax, {FOLD}
        sar eax, 10
    done:
        mov word ptr [ebx + {nx_rel_r}], ax
        neg eax
        mov word ptr [ebx + {nx_rel_l}], ax
        popad
        popfd
    """


def find_tip_stubs(c, tail):
    """f18_stores.py slot stubs for station 8 (wingtip): `F0 00 68 imm32(8 | rank<<8 | kind<<16) E8 rel32` + an i16
    table of C4 lists per kind.  Returns {side: (stub offset, [list offsets])}."""
    out = {}
    if TIP_ST is None: return out                 # no wingtip station (F18G-1): panels carry no store
    for rank, s in ((2, +1), (1, -1)):
        hits = [i for i in range(tail - 12) if c[i:i+3] == b'\xf0\x00\x68' and c[i+3] == TIP_ST and c[i+4] == rank and c[i+6] == 0
                and c[i+7] == 0xE8]
        assert len(hits) == 1, (rank, hits)
        o = hits[0]; tb = o + 12
        tgts = [tb + struct.unpack_from('<h', c, tb + 2 * k)[0] for k in range(16)]
        first = min(t for t in tgts if t > tb and c[t] == 0xC4 and c[t+1] == 0)
        nk = (first - tb) // 2
        lists = sorted(t for t in set(tgts[:nk]) if c[t] == 0xC4 and c[t+1] == 0)
        assert lists[0] == tb + 2 * nk and all(c[t+16:t+18] == b'\x00\x00' for t in lists), hex(o)
        out[s] = (o, lists)
    return out


def build(d, folded=False, grown=False):
    pe, secs, code, c = code_of(d)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    tail = bytes(c).find(SIG)
    thunk_old = find_thunk(c, tail)               # do_start_interp
    layout(c)
    # the hook at the main root
    assert c[ROOT_HOOK:ROOT_HOOK+2] == b'\x12\x00' and c[ROOT_HOOK+4] == 0x38, c[ROOT_HOOK:ROOT_HOOK+8].hex()
    BODY = ROOT_HOOK + 4 + struct.unpack_from('<h', c, ROOT_HOOK + 2)[0]
    CONT = ROOT_HOOK + 7 + struct.unpack_from('<h', c, ROOT_HOOK + 5)[0]
    assert c[BODY] in (0x06, 0x0C, 0x0E, 0x10) and c[CONT] == 0x38, (hex(BODY), hex(CONT))

    V, faces = main_faces(c)
    hinge = {}                                   # (x, fwd, up) -> slot
    inner_new, parts = {}, {+1: [], -1: []}
    canon = {}                                   # (side, top surface) -> cut points already used
    def snap(poly, s, top):
        """Cut points of neighbouring faces on the same surface that round to within 1 unit become one vertex:
        the rounded cut of two non-collinear edges otherwise leaves a sliver crack (F18-21/22, x>0 underside)."""
        L = canon.setdefault((s, top), [])
        out = []
        for q, uv, i in poly:
            if i is None:
                m = next((p for p in L if p[0] == q[0] and abs(p[1] - q[1]) <= 1 and abs(p[2] - q[2]) <= 1), None)
                if m is None: L.append(q)
                else: q = m
            out.append((q, uv, i))
        return out
    for f in faces:
        P = [(V[i], f['uv'][k] if f['uv'] else (0, 0), i) for k, i in enumerate(f['idx'])]
        xs = [p[0][0] for p in P]
        top = (struct.unpack_from('<3h', f['head'], 4)[1] > 0, f['kind'])
        for s in (+1, -1):
            if max(s * x for x in xs) <= H - OVERLAP: continue
            assert min(s * x for x in xs) > -H, 'face crosses both hinges'
            inn = snap(clip(P, s)[0], s, top)
            out = snap(clip(P, s, H - OVERLAP)[1], s, top)   # panel reaches OVERLAP inboard of the hinge (no seam)
            if len(out) >= 3 and f['kind'] != 'dn': parts[s].append((f, out, top))
            if max(s * x for x in xs) <= H: continue
            if len(inn) >= 3:
                idx = [i if i is not None else hinge.setdefault(q, HSLOT + len(hinge)) for q, uv, i in inn]
                inner_new[f['o']] = (s, idx, [t[1] for t in inn])
            else:
                inner_new[f['o']] = (s, None, None)
    # T-vertices: a vertex of a neighbouring panel face lying just outside an edge (within 1 unit) is added to
    # that edge, so the two faces meet instead of leaving a sliver (original F18 has one at (39,-10)-(46,-7)-(52,-3)
    # on the x>0 underside; folded it shows as a light crack).
    import numpy as np
    for s in (+1, -1):
        for n_, (f, poly, top) in enumerate(parts[s]):
            if top[1] in ('tc', 'to'): continue      # speed-brake panels: plan-view T-vertices would bend them (A6_7)
            others = {q for g, pp, t in parts[s] if t == top and g is not f for q, _, _ in pp}
            A = np.array([[q[0], q[1], 1] for q, _, _ in poly], float)
            U = np.array([uv for _, uv, _ in poly], float)
            coef = np.linalg.lstsq(A, U, rcond=None)[0]
            k = 0
            while k < len(poly):
                a, b = poly[k][0], poly[(k + 1) % len(poly)][0]
                ex, ef = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ef * ef
                best = None
                for q in others:
                    t = ((q[0] - a[0]) * ex + (q[1] - a[1]) * ef) / L2 if L2 else -1
                    dist = abs((q[0] - a[0]) * ef - (q[1] - a[1]) * ex) / L2 ** 0.5 if L2 else 9
                    if 0.05 < t < 0.95 and 0 < dist < 1.0 and q not in (a, b):
                        new = poly[:k + 1] + [(q, None, None)] + poly[k + 1:]
                        P2 = [p[0] for p in new]
                        cr = [(P2[(j+1) % len(P2)][0] - P2[j][0]) * (P2[(j+2) % len(P2)][1] - P2[(j+1) % len(P2)][1]) -
                              (P2[(j+1) % len(P2)][1] - P2[j][1]) * (P2[(j+2) % len(P2)][0] - P2[(j+1) % len(P2)][0]) for j in range(len(P2))]
                        if all(x >= 0 for x in cr) or all(x <= 0 for x in cr): best = q; break
                if best is not None:
                    uv = tuple(int(round(v)) for v in np.array([best[0], best[1], 1.0]) @ coef)
                    poly.insert(k + 1, (best, uv, None))
                    print(f'  panel face {f["o"]:#x}: T-vertex {best} added')
                k += 1
        parts[s] = [(f, poly) for f, poly, top in parts[s]]
        parts[s] = [(f, q) for f, poly in parts[s] for q in ail_split(poly, s)]
    assert HSLOT + len(hinge) <= 480, len(hinge)
    cut = [f['o'] for f in faces if f['kind'] != 'main' and f['o'] in inner_new]
    print('  sub faces clipped / removed:', len(cut))
    print(f'hinge |x|={H}: {len(hinge)} new hinge vertices, {len(inner_new)} faces clipped, '
          f'panel faces R {len(parts[1])} L {len(parts[-1])}')

    # ---- inboard pieces in place; a piece that grew (quad -> pentagon) is drawn from a copy in the new block
    # (F0 trampoline in its slot), so it keeps its place in the BSP.
    fo = {x['o']: x for x in faces}
    nrm = lambda f: struct.unpack_from('<3h', f['head'], 4)
    far = []
    def put(o, end, nb):
        if not (len(nb) == end - o or len(nb) + 3 <= end - o):     # does not fit: F0 trampoline to a copy in the block
            assert end - o >= 13, (hex(o), len(nb), end - o)
            far.append((o, nb, end)); print(f'  face {o:#x}: copy in the block ({len(nb)} B > slot {end - o} B)'); return
        c[o:o+len(nb)] = nb
        if len(nb) < end - o: c[o+len(nb):o+len(nb)+3] = b'\x38' + struct.pack('<h', end - (o + len(nb) + 3))
    removed = [o for o, (s_, idx, uv) in inner_new.items() if idx is None]
    for o, (s_, idx, uv) in inner_new.items():
        f = fo[o]; size = f['end'] - o
        if idx is not None:                                   # repeated corner after the hinge clip (crash fix)
            keep = [k for k in range(len(idx)) if idx[k] != idx[k - 1]]
            idx = [idx[k] for k in keep]; uv = [uv[k] for k in keep] if uv else uv
            if len(set(idx)) < 3: print(f'  inboard piece {o:#x}: degenerate, skipped'); idx = None
        if idx is None:
            c[o:o+3] = b'\x38' + struct.pack('<h', f['end'] - (o + 3)); continue
        put(o, f['end'], face_bytes(f, idx, uv, True))      # in place, or a copy in the block when it grew
    # ---- wingtip AIM-9 slots: out of the body tree, into the panel parts (panel-local C4 positions)
    stubs = find_tip_stubs(c, tail)
    for s, (o, lists) in stubs.items():
        calls = [i for i in range(tail - 4) if c[i:i+2] == b'\x12\x00' and i + 4 + struct.unpack_from('<h', c, i+2)[0] == o]
        assert len(calls) == 1, (s, calls)
        i = calls[0]; c[i:i+4] = b'\x38\x01\x00\x1e'          # jump over the call (to what followed it)
        for t in lists:
            x, u, fw = struct.unpack_from('<3h', c, t + 2)
            struct.pack_into('<3h', c, t + 2, x - s * H, u - UH, fw)

    # ---- new block
    hdr_src = next(t for t in (i + 16 + struct.unpack_from('<h', c, i+14)[0] for i in range(MAIN_END, tail - 16)
                               if c[i] == 0xC4 and c[i+1] == 0) if c[t] == 0x82 and c[t+1] == 0)
    HDR = bytes(c[hdr_src-6:hdr_src])

    def part_bytes(s, at):
        """at = offset of the part's 82 (after HDR).  Panel-local coords: origin (s*H, fwd 0, UH)."""
        pv = []
        fb = bytearray(); fbk = {'tc': bytearray(), 'to': bytearray()}; lo_hi = {'lo': bytearray(), 'hi': bytearray()}
        for f, poly in parts[s]:
            idx = []
            for q, uv, _ in poly:
                lq = (q[0] - s * H, q[1], q[2] - UH)
                if lq not in pv: pv.append(lq)
                idx.append(PSLOT + pv.index(lq))
            # 2026-12-27 crash fix: a split / clipped poly can repeat a corner (same panel vertex twice).  Such a
            # zero-area face made FA's flat filler write off-screen over the SH (fa_render 320x200, az 180 el 0):
            # drop repeated corners, skip what is left with < 3 corners or no area.
            keep = [k for k in range(len(idx)) if idx[k] != idx[k - 1]]
            poly = [poly[k] for k in keep]; idx = [idx[k] for k in keep]
            if len(set(idx)) < 3 or zero_area([q for q, uv, _ in poly]):
                print(f'  panel {s:+d}: degenerate face {f["o"]:#x} skipped'); continue
            # plane point (i8 x, up, fwd when 0x200) moves into the panel frame too
            f2 = dict(f); head = bytearray(f['head'])
            if f['fl'] & 0x60:
                if f['fl'] & 0x200:
                    px, pu, pf = struct.unpack_from('<3b', head, 10)
                    struct.pack_into('<3b', head, 10, px - s * H, pu - UH, pf)
                else:
                    px, pu, pf = struct.unpack_from('<3h', head, 10)
                    struct.pack_into('<3h', head, 10, px - s * H, pu - UH, pf)
            f2['head'] = bytes(head)
            fbb = face_bytes(f2, idx, [t[1] for t in poly], True)
            (fbk[f['kind']] if f['kind'] in fbk else fb).extend(fbb)
            if f['kind'] == 'to' and ALT_UP is not None:      # open brake: lower / upper panel by the tip chord plane
                lo_hi['lo' if sum(q[2] for q, uv, _ in poly) / len(poly) < ALT_UP else 'hi'].extend(fbb)
        b = bytearray(struct.pack('<BBHH', 0x82, 0, len(pv), PSLOT * 8)) + b''.join(struct.pack('<3h', *v) for v in pv)
        if ALT and (fbk['tc'] or fbk['to']):      # brake open / closed faces: the stock test picks one
            # [switch] A (open): 06 nodes on the tip chord plane (a node draws BOTH branches, A then B when
            # n.(eye + d) >= 0): N1(A = lower brake, B = N2(A = panel, B = upper brake)) -> eye above: lower, panel,
            # upper; below: upper, panel, lower; 00 00.   B (closed): panel faces, closed brake faces; 00 00.
            assert s not in stubs and not TIP_FIXED and ALT_UP is not None and lo_hi['lo'] and lo_hi['hi']
            f0, val = ALT
            assert c[f0:f0+5] == b'\xf0\x00\x66\x83\x3d', c[f0:f0+8].hex()
            lo, hi, tcb = bytes(lo_hi['lo']), bytes(lo_hi['hi']), bytes(fbk['tc'])
            def node(A, B):
                la, lb = len(A) + 1, len(B) + 1
                return struct.pack('<BB6h', 0x06, 0, 0, 0, 16384, -(ALT_UP - UH), 0, 0) + struct.pack('<hh', 5, la + 3) + \
                    b'\x38' + struct.pack('<h', la + lb) + A + b'\x1e' + B + b'\x1e'
            # the panel faces are drawn from one copy: a sub M (ends 1E) called from both branches (12)
            q = at + len(b)
            A_ = q + 34
            la = 21 + 4 + 1 + len(hi) + 1      # inner node size
            call1 = A_ + 21 + len(lo) + 1 + 21
            opn_len = 21 + len(lo) + 1 + la + 1 + 2
            B_ = A_ + opn_len; M_ = B_ + 4 + len(tcb) + 2
            call = lambda pos: b'\x12\x00' + struct.pack('<h', M_ - (pos + 4))
            opn = node(lo, node(call(call1), hi)) + b'\x00\x00'
            assert len(opn) == opn_len, (len(opn), opn_len)
            K = struct.unpack_from('<I', c, f0 + 5)[0]
            if K >= VA(tail) and thunk_new: K += thunk_new - thunk_old    # FA variable slot after the signature moves too
            b += b'\xf0\x00\x66\x83\x3d' + struct.pack('<I', K) + bytes([val]) + b'\x75\x0b'
            b += b'\x68' + struct.pack('<I', VA(A_)) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
            b += b'\x68' + struct.pack('<I', VA(B_)) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
            relocs.extend([q + 5 - tail, q + 13 - tail, q + 18 - tail, q + 24 - tail, q + 29 - tail])
            b += opn + call(B_) + tcb + b'\x00\x00'
            assert at + len(b) == M_
            b += fb + b'\x1e'
            return bytes(b)
        b += fb
        # tip store after the panel: tail jump (F0 trampoline; the stub is out of rel16 reach) into the slot stub,
        # whose C4 list ends with 00 00 = the end of this part
        if s not in stubs:                        # no wingtip station: plain part end
            if TIP_FIXED:                         # a fixed wingtip store (F18G ALQ-218) drawn after the panel
                tgt, (x, u, fw) = TIP_FIXED
                q = at + len(b)
                rel = tgt - (q + 16); assert -32768 <= rel < 32768, rel
                b += struct.pack('<BB6h', 0xC4, 0, s * x - s * H, u - UH, fw, 0, 0, 0) + struct.pack('<h', rel)
            return bytes(b + b'\x00\x00')
        jmp_at = at + len(b)
        b += b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(stubs[s][0])) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
        relocs.extend([jmp_at + 3 - tail, jmp_at + 8 - tail])
        return bytes(b)

    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    asm = lambda src: bytes(ks.asm(src, 0)[0])
    # layout: [F0 00][push contVA][x86 ... push thunk; ret][82 hinge][nodeR][nodeL][leafR][leafL][tbl][HDR partR][HDR partL]
    x0 = fold_x86(0x1000, 0x1000, 0x1000)
    probe = asm(x0)
    pre = 7 + 2                                   # pushfd pushad call(5) -> nx at +7 of the x86 (after push contVA)
    X86_AT = 2 + 5                                # after F0 00 + push imm32
    x86_len = len(probe) + 5 + 1                  # + push thunk + ret
    o = tail
    lay = {}
    lay['F0'] = o; o += X86_AT + x86_len
    lay['HV'] = o; o += 6 + 6 * len(hinge)
    lay['NR'] = o; o += 18                        # executed inline after the 82, then falls into BACK
    lay['BACK'] = o; o += 13
    o += o % 2
    lay['BODYT'] = o; o += 13                     # BODY is out of rel16 reach: F0 tail jump to it
    o += o % 2
    lay['NL'] = o; o += 20
    lay['LR'] = o; o += 18
    lay['LL'] = o; o += 18
    for i, (fo, nb, end) in enumerate(far):
        lay['OV', i] = o; o += len(nb) + 13
    o += o % 2
    lay['TBL'] = o; o += 16 * 8
    VA = lambda off: code['va'] + off
    relocs, thunk_new = [], 0
    lay['PR'] = o + len(HDR); pr = part_bytes(+1, lay['PR']); o += len(HDR) + len(pr); o += o % 2
    lay['PL'] = o + len(HDR); pl = part_bytes(-1, lay['PL']); o += len(HDR) + len(pl); o += o % 2
    L = o - tail
    ks_ = sorted(lay.items(), key=lambda kv: kv[1]); print('  layout', [(str(k), v - tail) for k, v in ks_], 'end', L)
    room = nxt - code['va'] - len(c)
    print(f'  block {L} B, room {room} B')
    if L > room:
        assert not grown
        return None, L - room
    thunk_new = thunk_old + L
    relocs = []
    pr = part_bytes(+1, lay['PR']); pl = part_bytes(-1, lay['PL'])
    nx = lay['F0'] + X86_AT + 7                   # label nx inside the x86
    roll_r, roll_l = lay['LR'] + 12, lay['LL'] + 12
    x86 = asm(fold_x86(lay['TBL'] - nx, roll_r - nx, roll_l - nx))
    assert len(x86) == len(probe), (len(x86), len(probe))
    blk = bytearray()
    blk += b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(lay['HV']))
    blk += x86 + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
    relocs += [lay['F0'] + 3 - tail, lay['F0'] + X86_AT + len(x86) + 1 - tail]
    assert len(blk) == lay['HV'] - tail
    blk += struct.pack('<BBHH', 0x82, 0, len(hinge), HSLOT * 8)
    for q, sl in sorted(hinge.items(), key=lambda kv: kv[1]): blk += struct.pack('<3h', *q)
    # nodes: value = n.(eye + d), >= 0 -> A then B
    k45 = 11585
    def node(at, n, dd, a, b):
        return struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2]) + \
            struct.pack('<hh', a - (at + 16), b - (at + 18)) + b'\x00\x00'
    assert len(blk) == lay['NR'] - tail
    blk += node(lay['NR'], (k45, k45, 0), (-H, -UH, 0), lay['NL'], lay['LR'])[:18]
    # after the body and panels: back to where the root hook continued (CONT)
    assert len(blk) == lay['BACK'] - tail
    blk += b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(CONT)) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
    relocs += [lay['BACK'] + 3 - tail, lay['BACK'] + 8 - tail]
    blk += b'\x00' * (lay['BODYT'] - tail - len(blk))
    blk += b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(BODY)) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
    relocs += [lay['BODYT'] + 3 - tail, lay['BODYT'] + 8 - tail]
    blk += b'\x00' * (lay['NL'] - tail - len(blk))
    blk += node(lay['NL'], (-k45, k45, 0), (H, -UH, 0), lay['BODYT'], lay['LL'])
    roll0 = FOLD if folded else 0
    for at, s, part in ((lay['LR'], +1, lay['PR']), (lay['LL'], -1, lay['PL'])):
        blk += struct.pack('<BB6h', 0xC4, 0, s * H, UH, 0, 0, 0, s * roll0) + struct.pack('<h', part - (at + 16)) + b'\x00\x00'
    for i, (fo, nb, end) in enumerate(far):      # face copy, then F0 back to the end of the original face
        assert len(blk) == lay['OV', i] - tail
        blk += nb
        q = len(blk) + tail
        blk += b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(end)) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
        relocs += [q + 3 - tail, q + 8 - tail]
        c[fo:fo+13] = b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(lay['OV', i])) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3'
        relocs += [fo + 3 - tail, fo + 8 - tail]
    blk += b'\x00' * (lay['TBL'] - tail - len(blk))
    blk += bytes(16 * 8)
    blk += HDR + pr + b'\x00' * ((lay['PL'] - len(HDR)) - (lay['PR'] + len(pr)))
    blk += HDR + pl
    blk += b'\x00' * (L - len(blk))
    assert len(blk) == L
    # root hook -> F0 trampoline to the block (13 bytes over the 18-byte hook area; CONT jump kept after it)
    t = bytearray(b'\xf0\x00' + b'\x68' + struct.pack('<I', VA(lay['F0'])) + b'\x68' + struct.pack('<I', VA(thunk_new)) + b'\xc3')
    c[ROOT_HOOK:ROOT_HOOK + len(t)] = t
    relocs += [ROOT_HOOK + 3 - tail, ROOT_HOOK + 8 - tail]
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blk), relocs), lay


def main():
    src, dst = sys.argv[1:3]
    d = bytes(open(src, 'rb').read())
    out, lay = build(d, '--folded' in sys.argv)
    if out is None:
        d = grow_vas(d, 0x1000)
        out, lay = build(d, '--folded' in sys.argv, grown=True)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B, panel C4s R {lay["LR"]:#x} L {lay["LL"]:#x}, roll {FOLD}')


if __name__ == '__main__':
    main()
