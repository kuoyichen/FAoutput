#!/usr/bin/env python3
"""S-3 Viking wing fold (Kuoyi 2026-12-27): the outer panels fold UP and over the fuselage about a fore-aft hinge
(roll, not the E-2 swing-aft).  Adapted from e2c_fold.py; the S-3 SH is the E-2 morphed by s3_build (no props
wrapper: the main-LOD root node 0x1030 is wrapped directly, like e2c_props did).  Asymmetric angles: the right
panel folds steeper (R_ROLL) and lies above the left one (L_ROLL) where they cross, so they never intersect.

E-2 notes kept below for the shared mechanics:

What it does (main LOD only, like f18_wing_fold.py):
  * hinge x = +-H just outboard of the nacelles.  Every wing face of the main BSP that crosses the hinge is clipped:
    the inboard piece replaces the face (an F0 trampoline to a copy with wide indices: the cut points are new
    vertices in slots HSLOT.. loaded by the new block before the body), the outboard piece goes into a panel part.
    Faces wholly outboard are jumped over (`38 rel`), the outer flap pieces (stock flap-state calls 0x464c / 0x4753
    raised, 0x46c5 / 0x47cc lowered) return at once: the panel always carries the raised flap (F6F_10 rule).
  * the insignia faces on the outer wing (E0 slot + face + E2) go into the panels too.
  * caps close the wing section at the hinge: one on the stub (drawn after the body) and one on the panel root.
  * each panel is a C4 part at the pivot (lower leading edge at the hinge, F6F_8) turned by heading + pitch:
    pitch FOLD_PITCH (leading edge down, upper surface outboard) and heading +-FOLD_HDG (span swung aft along the
    fuselage), driven by a per-aircraft fold timer (F6F rules: gear down, stopped, on the ground, thrust < 20 %;
    4 s fold, 3 s unfold, snap when the aircraft was not drawn for a while).
  * draw order: the props wrapper 0x8f5f (6C eye-fwd >= 38: body, else blades first) keeps the props; its body
    branch now enters the new block: right plane node (eye on the right panel side: [left node], right panel, else
    right panel first), left plane node (eye on the left panel side: body + stub caps, left panel; else the other
    way).  Planes: (+-x - H + PLX) + NU (up - pivot up) >= 0.
Then stable_part/fold_static.py turns the spread AND folded poses into static (body-frame) drawings (Kuoyi rule).

Usage: e2c_fold.py IN.SH OUT.SH [--folded]      (--folded: static full-fold angles in the C4s, for previews)
"""
import os, sys, struct, json, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
SHGEN = os.path.dirname(HERE)
sys.path.insert(0, SHGEN); sys.path.insert(0, os.path.join(SHGEN, 'stable_part'))
from sh_subdivide import pe_sections, parse_face, insert_blocks
from f18g_growler import grow_vas
from f18_stores import find_thunk
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
H = int(os.environ.get('S3_H', 46))              # hinge |x| (real: just outboard of the nacelles)
OVERLAP = 1                                      # panel starts this far inboard (FA rounds C4 placement)
FOLD_HDG, FOLD_PITCH = 0, 0
R_ROLL = float(os.environ.get('S3_RROLL', 160))     # right panel (steeper, on top where they cross)
L_ROLL = float(os.environ.get('S3_LROLL', 170))
RSIGN = int(os.environ.get('S3_RSIGN', 1))         # C4 roll sign that lifts the right panel
PLX = int(os.environ.get('S3_PLX', 1))         # order plane: x = H - PLX at pivot height ...
NU = float(os.environ.get('S3_NU', 3.0))         # ... leaning outboard with height
HSLOT, PSLOT = 600, 650                          # gear 520..595, blades / dome 460..509
FOLD_THR = 20                                    # % thrust: above it the wings spread (F6F)
REST_AGL = 28                                    # E2C rest height (rotor_stop profile)
ROOT = 0x1030                                    # main LOD root 06 node (stock E2C), followed by a 38 jump
FLAP_UP, FLAP_DN = (0x464c, 0x4753), (0x46c5, 0x47cc)
MAIN_BUF = 0x80
HDR = struct.pack('<3h', 200, 100, 200)
CAP_FL, CAP_COL = 0x661, 152                     # untextured single colour, normal + i8 plane point, wide indices


def deg(a): return int(round(a * 65536 / 360))


DROP = 0.0      # folded panel this much lower and further aft than a fold about its LE


def rot_m(hdg, pitch):
    """FA C4 rotation (sh_flow.js rotateDeg, roll 0) as a matrix on (x, up, fwd)"""
    def r(v):
        x, y, z = v; p = -math.radians(pitch); h = math.radians(hdg)
        y, z = y * math.cos(p) - z * math.sin(p), y * math.sin(p) + z * math.cos(p)
        return [x * math.cos(h) + z * math.sin(h), y, -x * math.sin(h) + z * math.cos(h)]
    cols = [r(e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    return [[cols[j][i] for j in range(3)] for i in range(3)]


def pivot_for(le, s):
    """C4 centre P (x, up, fwd) so that the folded panel's lower leading edge lands at le + (0, -DROP, -DROP):
    P + R (le - P) = le', least squares ((I - R) is singular along the rotation axis; the wanted move is almost
    square to it)"""
    import numpy as np
    M = np.array(rot_m(s * FOLD_HDG, FOLD_PITCH))
    A = np.eye(3) - M
    b = np.array(le, float) + np.array([0, -DROP, -DROP]) - M @ np.array(le, float)
    P = np.linalg.lstsq(A, b, rcond=None)[0]
    got = P + M @ (np.array(le, float) - P)
    print(f'  side {s}: pivot {np.round(P, 1)}, folded LE {np.round(got, 1)}')
    return tuple(int(round(v)) for v in P)


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def flow(path):
    j = path + '.flow.json'
    subprocess.run(['node', os.path.join(SHGEN, 'e2c', 'flow_faces.cjs'), path, j], check=True)
    return json.load(open(j))


def clip(P, s, Hc):
    """P: [(xyz, uv, slot)]; returns (inner, outer) polygons cut at x = s*Hc (cut points rounded, slot None)"""
    inner, outer = [], []
    k = len(P)
    for i in range(k):
        a, b = P[i], P[(i + 1) % k]
        ia, ib = s * a[0][0] <= Hc, s * b[0][0] <= Hc
        (inner if ia else outer).append(a)
        if ia != ib:
            t = (Hc - s * a[0][0]) / (s * b[0][0] - s * a[0][0])
            q = (s * Hc, round(a[0][1] + t * (b[0][1] - a[0][1])), round(a[0][2] + t * (b[0][2] - a[0][2])))
            uv = None if a[1] is None else tuple(round(a[1][j] + t * (b[1][j] - a[1][j])) for j in range(2))
            inner.append((q, uv, None)); outer.append((q, uv, None))
    dedup = lambda L: [L[i] for i in range(len(L)) if L[i][0] != L[i - 1][0]]
    return dedup(inner), dedup(outer)


def face_rec(raw, idx, uv, head=None):
    """FC record with wide indices (u8 UVs kept when they still fit)"""
    fl = raw['fl'] | 0x400
    if fl & 2: fl = (fl & ~2) | 1          # Gouraud needs F6 brightness per slot: new slots have none -> single colour
    if uv is not None:
        if not (fl & 0x100 and all(0 <= v <= 255 for t in uv for v in t)): fl &= ~0x100
    hd = bytearray(head if head is not None else raw['head'])
    struct.pack_into('<H', hd, 0, fl)
    b = bytearray([0xFC]) + hd + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx)
    if uv is not None: b += b''.join(struct.pack('<BB' if fl & 0x100 else '<HH', *t) for t in uv)
    return bytes(b)


def shift_head(raw, dx, du, df):
    """plane point (x, up, fwd) moved into a frame at (dx, du, df)"""
    hd = bytearray(raw['head'])
    if raw['fl'] & 0x60:
        if raw['fl'] & 0x200:
            p = struct.unpack_from('<3b', hd, 10); r = (p[0] - dx, p[1] - du, p[2] - df)
            assert all(-128 <= v <= 127 for v in r), r
            struct.pack_into('<3b', hd, 10, *r)
        else:
            p = struct.unpack_from('<3h', hd, 10); struct.pack_into('<3h', hd, 10, p[0] - dx, p[1] - du, p[2] - df)
    return bytes(hd)


def hull(pts):
    """convex hull of 2D points (counter-clockwise)"""
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def cap_rec(slots_pts, nx, plane_pt):
    """flat untextured cap in the plane x = const facing +nx: slots_pts [(slot, (x, fwd, up))]"""
    P2 = {(p[1], p[2]): sl for sl, p in slots_pts}
    hl = hull(list(P2))                  # ccw in (fwd, up)
    # (fwd, up) ccw seen from +x ... FA winding: match the wing faces (normal from the point order) -> test below
    if nx > 0: hl = hl[::-1]           # skill: sum Pk x Pk+1 points INTO the shape
    idx = [P2[q] for q in hl]
    hd = struct.pack('<HH3h3b', CAP_FL, CAP_COL, nx * 32767, 0, 0, *plane_pt)
    return bytes([0xFC]) + hd + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx)


LODSEL = os.environ.get('E2_LODSEL', '1') == '1'
LOD_OPS = (0x5a, 0x62, 0x6a)                     # C8 / C8 / A6 switches to the low-detail LODs (header)
LOD0 = 0x70                                      # E2 texture op, then the main LOD 82 at 0x80
SEL_AT = 0x46c6                                  # dead bytes of the lowered outer flap piece 0x46c5 (returns at once now)
SEL_END = 0x4753


def lod_selector(c, CB, thunk_old, tail):
    """Parked aircraft always use the main LOD (only it folds): the header's LOD switches jump to entry stubs that
    keep their low-detail target unless the aircraft is parked (same test as the fold), then go to the main LOD.
    Returns the CODE offsets of the absolute dwords (the last one is the thunk push, value set by the caller)."""
    fagl = (REST_AGL + 3) << 8
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    tg = {}
    for p in LOD_OPS:
        if c[p] == 0xC8: tg[p] = p + 8 + h16(p + 6)
        else: assert c[p] == 0xA6; tg[p] = p + 6 + h16(p + 2)
    targets = sorted(set(tg.values()))
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    ent = {}
    src = []
    for k, t in enumerate(targets):
        src += [f'e{k}:', '.byte 0xf0, 0x00', f'push {CB + t:#x}', 'jmp common']
    src += ['common:', 'pushfd', 'pushad',
            'mov ecx, dword ptr [0x51ce26]', 'test ecx, ecx', 'jle out',
            'movzx edx, word ptr [0x580bec]', 'cmp cx, dx', 'jne out',
            'mov esi, dword ptr [edx*4 + 0x553848]', 'test esi, esi', 'je out',
            'cmp byte ptr [esi], 4', 'jne out',
            'test byte ptr [esi + 0x16f], 0x40', 'jz out',
            'mov edx, dword ptr [esi + 0x34]', 'add edx, 0xff', 'cmp edx, 0x1fe', 'ja out',
            'mov edx, dword ptr [esi + 0x15]', 'sub edx, dword ptr [esi + 0x2f]', f'cmp edx, {fagl}', 'jg out',
            f'cmp dword ptr [esi + 0x1ee], {FOLD_THR << 8}', 'jge out',
            f'mov dword ptr [esp + 36], {CB + LOD0:#x}',
            'out:', 'popad', 'popfd', 'push 0x12345678', 'ret']
    code, _ = ks.asm('\n'.join(src), CB + SEL_AT)
    b = bytes(code)
    assert SEL_AT + len(b) <= SEL_END, len(b)
    # entry offsets: each entry is 2 + 5 + 2 bytes (jmp short)
    rel = []
    for k, t in enumerate(targets):
        e = SEL_AT + 9 * k
        assert b[9 * k:9 * k + 3] == b'\xf0\x00\x68' and struct.unpack_from('<I', b, 9 * k + 3)[0] == CB + t
        ent[t] = e; rel.append(e + 3)
    i = b.find(struct.pack('<I', CB + LOD0)); assert i > 0; rel.append(SEL_AT + i)
    i = b.find(struct.pack('<I', 0x12345678)); assert i > 0; rel.append(SEL_AT + i)
    c[SEL_AT:SEL_AT + len(b)] = b
    for p in LOD_OPS:
        e = ent[tg[p]]
        if c[p] == 0xC8: struct.pack_into('<h', c, p + 6, e - (p + 8))
        else: struct.pack_into('<h', c, p + 2, e - (p + 6))
    print(f'LOD selector at {SEL_AT:#x} ({len(b)} B): parked -> main LOD, targets', [hex(t) for t in targets])
    return [r for r in rel]


def fold_x86(r_tbl, r_wr, r_wl, hd, pd, r_nr=0x1000, r_nl=0x1000, nuk=0):
    fagl = (REST_AGL + 3) << 8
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
        jz ftgt
        mov edx, dword ptr [esi + 0x34]
        add edx, 0xff
        cmp edx, 0x1fe
        ja ftgt
        mov edx, dword ptr [esi + 0x15]
        sub edx, dword ptr [esi + 0x2f]
        cmp edx, {fagl}
        jg ftgt
        cmp dword ptr [esi + 0x1ee], {FOLD_THR << 8}
        jge ftgt
        mov edi, 1024
    ftgt:
        mov eax, ecx
        and eax, 15
        lea edx, [ebx + eax*8 + {r_tbl}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edx], cx
        jne fsnap
        mov esi, eax
        sub esi, dword ptr [edx + 4]
        cmp esi, 256
        ja fsnap
        mov dword ptr [edx + 4], eax
        movzx eax, word ptr [edx + 2]
        cmp eax, edi
        jl fup
        imul esi, esi, 341
        shr esi, 8
        sub eax, esi
        cmp eax, edi
        jge fstore
        mov eax, edi
        jmp fstore
    fup:
        imul esi, esi, 256
        shr esi, 8
        add eax, esi
        cmp eax, edi
        jle fstore
        mov eax, edi
        jmp fstore
    fsnap:
        mov word ptr [edx], cx
        mov dword ptr [edx + 4], eax
        mov eax, edi
    fstore:
        mov word ptr [edx + 2], ax
        mov ecx, eax
        imul ecx, ecx, {hd}
        sar ecx, 10
        imul eax, eax, {pd}
        sar eax, 10
        jmp put
    done:
        xor ecx, ecx
        xor eax, eax
    put:
        mov word ptr [ebx + {r_wr + 12}], cx
        mov word ptr [ebx + {r_wl + 12}], ax
        mov edx, {nuk}
        test ecx, ecx
        jnz nr1
        xor edx, edx
    nr1:
        mov word ptr [ebx + {r_nr + 6}], dx
        mov edx, {nuk}
        test eax, eax
        jnz nl1
        xor edx, edx
    nl1:
        mov word ptr [ebx + {r_nl + 6}], dx
        popad
        popfd
    """


def build(d, folded=False):
    pe, secs, code, c = code_of(d)
    CB = code['va']
    nxt = min(s['va'] for s in secs if s['va'] > CB)
    tail = bytes(c).find(SIG)
    thunk_old = find_thunk(c, tail)
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    assert c[ROOT] == 0x06 and c[ROOT + 18] == 0x38
    rA = ROOT + 16 + h16(ROOT + 14); rB = ROOT + 18 + h16(ROOT + 16)

    tmp = '/tmp/_e2c_fold_in.SH'; open(tmp, 'wb').write(d)
    J = flow(tmp)
    assert not J['error'] and not J['unknown'], (J['error'], J['unknown'])
    bufo = [b['o'] for b in J['bufs']]
    wing, seen = [], set()
    for f in J['faces']:
        if f['inst'] != 0 or f['o'] in seen: continue
        bos = {bufo[s[0]] for s in f['src']}
        if not bos <= {MAIN_BUF, *FLAP_UP}: continue
        xs = [p[0] for p in f['pts']]; ys = [p[1] for p in f['pts']]
        if min(ys) < -50 or max(abs(x) for x in xs) <= H - OVERLAP: continue
        seen.add(f['o']); wing.append(f)
    print(f'wing faces outboard of |x| {H - OVERLAP}: {len(wing)}')

    hinge = {}                         # (x, fwd, up) -> slot
    canon = {}
    def snap(poly, s, up_side):
        L = canon.setdefault((s, up_side), [])
        out = []
        for q, uv, i in poly:
            if i is None:
                m = next((p for p in L if p[0] == q[0] and abs(p[1] - q[1]) <= 1 and abs(p[2] - q[2]) <= 1), None)
                if m is None: L.append(q)
                else: q = m
            out.append((q, uv, i))
        return out
    panels = {+1: [], -1: []}          # (raw, poly, insignia prefix bytes, suffix bytes)
    replace, remove = {}, []
    for f in wing:
        raw = parse_face(c, f['o'])
        assert raw and raw['end'] == f['end'], hex(f['o'])
        xs = [p[0] for p in f['pts']]
        s = 1 if max(xs) > -min(xs) else -1
        assert min(s * x for x in xs) > -H, 'face crosses both hinges'
        P = [(tuple(f['pts'][k]), tuple(raw['uv'][k]) if raw['uv'] else None, f['idx'][k]) for k in range(len(f['pts']))]
        up_side = struct.unpack_from('<3h', raw['head'], 4)[1] > 0 if raw['fl'] & 0x60 else True
        pre = suf = b''
        if c[f['o'] - 4] == 0xE0 and c[f['o'] - 3] == 0: pre = bytes(c[f['o'] - 4:f['o']])
        if c[raw['end']] == 0xE2 and c[raw['end'] + 1] == 0: suf = bytes(c[raw['end']:raw['end'] + 16])
        inn = snap(clip(P, s, H)[0], s, up_side)
        out = snap(clip(P, s, H - OVERLAP)[1], s, up_side)
        if len(out) >= 3: panels[s].append((raw, out, pre, suf))
        in_flap = {bufo[x[0]] for x in f['src']} != {MAIN_BUF}
        if in_flap or max(s * x for x in xs) <= H: continue
        if len(inn) >= 3:
            idx = [i if i is not None else hinge.setdefault(q, HSLOT + len(hinge)) for q, uv, i in inn]
            replace[f['o']] = (raw, idx, [t[1] for t in inn] if raw['uv'] else None)
        else:
            remove.append(raw)
    print(f'hinge |x|={H}: {len(hinge)} hinge vertices, {len(replace)} faces clipped, {len(remove)} removed, '
          f'panel faces R {len(panels[1])} L {len(panels[-1])}')
    assert HSLOT + len(hinge) <= PSLOT

    # pivot: lower leading edge at the hinge (max fwd, then min up among cut points of each side)
    piv = {}
    for s in (1, -1):
        cp = [q for q in hinge if q[0] == s * H]
        fmax = max(q[1] for q in cp)
        lead = [q for q in cp if q[1] >= fmax - 3]
        piv[s] = (s * H, max(q[2] for q in cp), fmax)            # (x, up, fwd): upper skin at the hinge
    le = {s: piv[s] for s in piv}
    if DROP:          # C4 centre off the wing: the folded panel ends DROP lower and DROP further aft (see pivot_for)
        for s in (1, -1): piv[s] = pivot_for(le[s], s)
    print('lower leading edge at the hinge (x, up, fwd):', le[1], 'C4 pivots:', piv)

    for raw in remove:                                     # wholly outboard: jump over the face
        c[raw['o']:raw['o'] + 3] = b'\x38' + struct.pack('<h', raw['end'] - (raw['o'] + 3))
    for a in FLAP_UP + FLAP_DN:                            # outer flap pieces: return at once
        assert c[a] == 0x82
        c[a] = 0x1E
    lod_relocs = []
    if LODSEL: lod_relocs = lod_selector(c, CB, thunk_old, tail)

    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
    asm = lambda src: bytes(ks.asm(src, 0)[0])
    VA = lambda off: CB + off

    # ---- panel parts (panel-local: origin at the pivot)
    def panel_bytes(s):
        px, pu, pf = piv[s]
        pv, body, ins = [], bytearray(), bytearray()
        def vid(q):
            lq = (q[0] - px, q[1] - pf, q[2] - pu)           # 82 order (x, fwd, up)
            if lq not in pv: pv.append(lq)
            return PSLOT + pv.index(lq)
        for raw, poly, pre, suf in panels[s]:
            idx = [vid(q) for q, uv, _ in poly]
            rec = face_rec(raw, idx, [t[1] for t in poly] if raw['uv'] else None, shift_head(raw, px, pu, pf))
            if pre: ins += pre + rec + suf
            else: body += rec
        # root cap at x = s*(H - OVERLAP), facing inboard
        rp = [q for raw, poly, pre, suf in panels[s] for q, uv, i in poly if i is None and q[0] == s * (H - OVERLAP)]
        cap = cap_rec([(vid(q), q) for q in set(rp)], -s, (-s * OVERLAP, 0, 0))
        b = bytearray(struct.pack('<BBHH', 0x82, 0, len(pv), PSLOT * 8)) + b''.join(struct.pack('<3h', *v) for v in pv)
        assert PSLOT + len(pv) <= 700, len(pv)
        CAPAT[s] = (len(b) + len(body), len(cap))        # v6: cap_skip.py jumps over it in the spread static part
        return bytes(b + body + cap + ins + b'\x00\x00')
    CAPAT = {}
    PR, PLb = panel_bytes(1), panel_bytes(-1)
    # v6 (Kuoyi 2026-12-28 穿透): the stub caps were drawn with the body, i.e. AFTER the panel whenever the eye was on
    # the body side of the tilted panel plane (low eyes outboard of the hinge) -> a dark hexagon over the spread wing.
    # Now each stub cap runs just before its own panel C4 record (fall-through), in both node branches.
    capR, capL = [cap_rec([(sl, q) for q, sl in hinge.items() if q[0] == s * H], s,
                          (s * H, piv[s][1], piv[s][2])) for s in (1, -1)]

    # ---- block layout
    RR, RL = RSIGN * deg(R_ROLL), -RSIGN * deg(L_ROLL)
    probe = asm(fold_x86(0x1000, 0x1000, 0x1000, RR, RL))
    lay, o = {}, tail
    lay['F0'] = o; o += 7 + len(probe) + 6
    o += o % 2
    lay['HV'] = o; o += 6 + 6 * len(hinge)
    lay['NR'] = o; o += 19
    lay['NL'] = o; o += 19
    lay['BODY'] = o; o += 4 + 1
    lay['RC'] = o; o += 19
    o += o % 2
    o += (o + len(capR)) % 2                             # pad before the cap: the C4 record after it stays even
    lay['CR'] = o; o += len(capR)
    lay['WR'] = o; o += 18
    o += (o + len(capL)) % 2
    lay['CL'] = o; o += len(capL)
    lay['WL'] = o; o += 18
    lay['TBL'] = o; o += 16 * 8
    lay['PR'] = o + 6; o += 6 + len(PR); o += o % 2
    lay['PL'] = o + 6; o += 6 + len(PLb); o += o % 2
    copies = []
    for fo, (raw, idx, uv) in sorted(replace.items()):
        nb = face_rec(raw, idx, uv)
        lay['OV', fo] = o; copies.append((fo, raw, nb)); o += len(nb) + 13; o += o % 2
    L = o - tail
    room = nxt - CB - len(c)
    print(f'block {L} B, room {room} B')
    if L > room: return None, L - room
    thunk = thunk_old + L
    relocs = []
    blk = bytearray()
    def at(name): return lay[name] - tail
    def pad_to(name):
        assert len(blk) <= at(name), (name, len(blk), at(name)); blk.extend(bytes(at(name) - len(blk)))
    nx = lay['F0'] + 7 + 7                               # label nx: after F0 00, push imm32, pushfd, pushad, call
    # v6 (Kuoyi 2026-12-28 穿透): the order planes lean outboard with height (NU) only while the panels fold / are
    # folded; spread (angle 0) they are upright (x = H - PLX), else low eyes drew the body (fin) over the spread wing
    Kn0 = 32000 / math.hypot(1, NU)
    x86 = asm(fold_x86(lay['TBL'] - nx, lay['WR'] - nx, lay['WL'] - nx, RR, RL, lay['NR'] - nx, lay['NL'] - nx, int(round(NU * Kn0))))
    assert len(x86) == len(probe)
    blk += b'\xf0\x00\x68' + struct.pack('<I', VA(lay['HV'])); relocs.append(lay['F0'] + 3 - tail)
    blk += x86 + b'\x68' + struct.pack('<I', VA(thunk)) + b'\xc3'; relocs.append(lay['F0'] + 7 + len(x86) + 1 - tail)
    pad_to('HV')
    blk += struct.pack('<BBHH', 0x82, 0, len(hinge), HSLOT * 8)
    for q, sl in sorted(hinge.items(), key=lambda kv: kv[1]): blk += struct.pack('<3h', *q)
    K = 16384
    def node(p, n, dd, a, b):
        return struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2]) + \
            struct.pack('<hh', a - (p + 16), b - (p + 18))
    pu = piv[1][1]
    Kn = 32000 / math.hypot(1, NU)
    nn = (int(round(Kn)), int(round(NU * Kn)), 0)
    pad_to('NR'); blk += node(lay['NR'], nn, (-(H - PLX), -pu, 0), lay['NL'], lay['CR']) + b'\x1e'
    pad_to('NL'); blk += node(lay['NL'], (-nn[0], nn[1], 0), (H - PLX, -piv[-1][1], 0), lay['BODY'], lay['CL']) + b'\x1e'
    pad_to('BODY'); blk += b'\x12\x00' + struct.pack('<h', lay['RC'] - (lay['BODY'] + 4)) + b'\x1e'
    RC = lay['RC']; node0 = bytearray(c[ROOT:ROOT + 18])
    struct.pack_into('<hh', node0, 14, rA - (RC + 16), rB - (RC + 18))
    pad_to('RC'); blk += node0 + b'\x1e'
    for nm, s, part in (('WR', 1, 'PR'), ('WL', -1, 'PL')):
        pad_to('C' + nm[1]); blk += capR if s > 0 else capL
        pad_to(nm)
        p = piv[s]
        roll = (RR if s > 0 else RL) if folded else 0
        blk += struct.pack('<BB6h', 0xC4, 0, p[0], p[1], p[2], 0, 0, roll) + \
            struct.pack('<h', lay[part] - (lay[nm] + 16)) + b'\x00\x00'
    pad_to('TBL'); blk += bytes(16 * 8)
    pad_to('PR'); blk[-6:] = HDR; blk += PR
    pad_to('PL'); blk[-6:] = HDR; blk += PLb
    for fo, raw, nb in copies:
        pad_to(('OV', fo))
        blk += nb
        q = len(blk)
        blk += b'\xf0\x00\x68' + struct.pack('<I', VA(raw['end'])) + b'\x68' + struct.pack('<I', VA(thunk)) + b'\xc3'
        relocs += [q + 3, q + 8]
        assert raw['end'] - fo >= 13, hex(fo)
        c[fo:fo + 13] = b'\xf0\x00\x68' + struct.pack('<I', VA(lay['OV', fo])) + b'\x68' + struct.pack('<I', VA(thunk)) + b'\xc3'
        relocs += [fo + 3 - tail, fo + 8 - tail]
    blk.extend(bytes(L - len(blk)))
    assert len(blk) == L
    # root: call the new block, then the original 38 continuation
    patch = b'\x12\x00' + struct.pack('<h', lay['F0'] - (ROOT + 4)) + b'\x38' + struct.pack('<h', (ROOT + 18) - (ROOT + 7))
    c[ROOT:ROOT + 18] = patch + b'\x1e' * (18 - len(patch))
    if LODSEL:                                             # the selector's thunk push: final thunk VA
        struct.pack_into('<I', c, lod_relocs[-1], VA(thunk))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), relocs, extra_abs=lod_relocs)
    json.dump({'caps': [[lay['PR'] + CAPAT[1][0], CAPAT[1][1]], [lay['PL'] + CAPAT[-1][0], CAPAT[-1][1]]]},
              open('fold_caps.json', 'w'))
    return out, lay


def main():
    src, dst = sys.argv[1:3]
    folded = '--folded' in sys.argv
    d = bytes(open(src, 'rb').read())
    out, lay = build(d, folded)
    if out is None:
        d = bytes(grow_vas(d, (lay + 0x1fff) & ~0xFFF))
        out, lay = build(d, folded)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: {len(out)} B, W records R {lay["WR"]:#x} L {lay["WL"]:#x}  fold_static: {lay["WR"]:x},{lay["WL"]:x} 0 0 {RSIGN * deg(R_ROLL)}  FS_LEFT=0,0,{-RSIGN * deg(L_ROLL)}')


if __name__ == '__main__':
    main()
