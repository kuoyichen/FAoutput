"""U-2 copy of tools/shgen/sr71/sr_core.py (thread "打造擬真 U-2", 2026-11-28).  Additions:
  * Gear.wheels: wheels inside a gear part = nested C4 to a shared wheel sub-part (two textured hub discs,
    0xFF outside the circle), whose pitch is set every frame by the F-14 spin x86 (tools/shgen/f14_gear.py v3+,
    approved in game): speed = dword [obj + 0x34] >> 8 ft/s, obj = [0x553848 + word [0x580BEC] * 4], angle per
    object (32-entry table SPIN_TBL), 2 rev/s at 180 kts, no spin at 0 or above 180 kts
  * Gear(var='POGO'): a static part drawn only while the gear is down AND the speed is under POGO_FT_S
    (U-2 pogo wheels fall away on the take-off roll and are put back by the ground crew after landing)
Original description:
New-shape SH builder (mass-upgrade thread, 2026-11-27): a generated high LOD (fuselage lofts, lifting
surfaces, canopy, gear parts, propeller / rotor discs) wrapped into a donor SH's PE file.

Method = the Airwolf pipeline (tools/shgen/glb2sh, proven in game: gear C4 parts with the 14-byte part header,
rotor discs with op 40 frames, F6 Gouraud normals, painter tree from bsp.Order):
  * donor keeps: PE wrapper, header ops (F2, C8 LOD switches, A6 detail skip, E2 texture), the import thunks
    (_PLgearDown, _PLgearPos, ... , do_start_interp), the F2 trailer and the signature
  * replaced: everything from the first 82 up to the trailer (all of the donor's LODs); the C8 switches point at
    the E2 op, so the new high LOD is drawn at every distance; A6 points at a '1E 1E' in the new block
  * header: CODE+4 bounding radius, CODE+8 EXT (x, up, fwd) ~2.3x the extents, trailer radius + bbox from the
    new geometry (ground = lowest wheel point)
Mesh coordinates: (x right, y fwd, z up), SH units.
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.join(HERE, '..', '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'shuttle'))
for p in (os.path.join(REPO, 'tools', 'shgen', 'glb2sh'), os.path.join(REPO, 'tools', 'shgen'), os.path.join(HERE, '..'), HERE):
    if p not in sys.path: sys.path.insert(0, p)
import numpy as np
import bsp
from bsp import Face, Obj, Order, count
from shasm import Asm
from mesh import Mesh
from sh_subdivide import pe_sections
from f18g_growler import grow_vas

from sh_inspect import load, thunks
import hdr

bsp.EPS = 0.6
SAR = lambda k: b'\x66\xC1\xF8' + bytes([k])
NEG = b'\x66\xF7\xD8'
PART_HDR_PREFIX = bytes.fromhex('ffff00006a000800')        # + EXT (3 words) = 14 bytes before each part 82
GLASS_UV = None                                            # (u, v, size) of a glass texture patch, or None = flat


# ------------------------------------------------------------------ face bytes
UNLIT = 0x1000              # colour flag: draw the flat face without lighting (YF-23 exhaust troughs, 2026-12-22)
def fbytes(ids, V, col, nrm, flat):
    P = np.array([V[i] for i in ids], float)
    fl = 0x270 | (0x01 if flat else 0x03)
    if col & UNLIT: fl = (fl & ~0x22) | 0x01; col &= 0xFF      # unlit flat (true black: col 160, F14W lighting rule)
    if any(i > 255 for i in ids): fl |= 0x400
    n = nrm
    nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
    cen = P.mean(0); pt = [int(round(cen[0])), int(round(cen[2])), int(round(cen[1]))]
    if any(abs(x) > 127 for x in pt): fl &= ~0x200
    b = bytearray(struct.pack('<BHH', 0xFC, fl, col)) + struct.pack('<hhh', *nn)
    b += struct.pack('<bbb', *pt) if fl & 0x200 else struct.pack('<hhh', *pt)
    b.append(len(ids))
    b += b''.join(struct.pack('<H', i) for i in ids) if fl & 0x400 else bytes(ids)
    return bytes(b)


def tex_face(ids, V, nrm, uv):
    P = np.array([V[i] for i in ids], float)
    nn = [int(round(nrm[0] * 32767)), int(round(nrm[2] * 32767)), int(round(nrm[1] * 32767))]
    cen = P.mean(0); pt = [int(round(cen[0])), int(round(cen[2])), int(round(cen[1]))]
    fl = 0x64C
    if any(abs(x) > 127 for x in pt): fl &= ~0x200
    b = bytearray(struct.pack('<BHH', 0xFC, fl, 0)) + struct.pack('<hhh', *nn)
    b += struct.pack('<bbb', *pt) if fl & 0x200 else struct.pack('<hhh', *pt)
    b.append(len(ids)); b += b''.join(struct.pack('<H', i) for i in ids)
    b += b''.join(struct.pack('<HH', u, v) for u, v in uv)
    return bytes(b)


STRICT_PROGRESS = False   # True (ww2auto 2026-12-14): objects on a split plane count on their centre's side (other
                          # builders keep the old trees byte-identical)


class DeepOrder(Order):
    """bsp.Order with a deeper split limit (big multi-part meshes hit depth 40 and fell back to a cyclic list)."""
    MAXD = 40

    def build(s, faces, objs, depth=0):
        faces = [f for f in faces if f is not None]
        if depth == 0 and os.environ.get('U2_ORDER_DUMP') and len(faces) > 200:   # debug: main tree inputs
            import pickle
            pickle.dump(dict(V=list(s.V), faces=[(f.ids, f.P, f.n, f.d) for f in faces],
                             objs=[(o.name, o.lo, o.hi) for o in objs], force=getattr(s, 'force', None)),
                        open(os.environ['U2_ORDER_DUMP'], 'wb'))
        if depth == 0 and getattr(s, 'force', None):
            planes, s.force = s.force, None
            return s._forced(faces, objs, planes)
        els = faces + objs
        if not els: return ('leaf', [], [])
        E = bsp.occl_graph(els)
        comps = bsp.sccs(E)
        big = [c for c in comps if len(c) > 1]
        if big and depth > s.MAXD:                          # painter order cannot be guaranteed here (visible overdraw)
            print('WARNING: draw-order cycle left at depth', depth, [len(c) for c in big][:6])
        if not big or depth > s.MAXD:
            # i -> j means i may obscure j, so j is drawn first. Tarjan pops a component only after
            # every component it reaches, so its output order is already the draw order.
            # a cycle left at the depth limit is drawn with the faces sorted by plane offset (n . centre): a detail
            # sitting on the hull (window, windscreen, exhaust) has the larger offset, so it is drawn after the hull
            def key(v):
                e = els[v]
                return e.d if isinstance(e, Face) else -1e9
            order = [els[v] for c in comps for v in (sorted(c, key=key) if len(c) > 1 else c)]
            return ('list', order)
        comp = max(big, key=len)
        cf = [els[v] for v in comp if isinstance(els[v], Face)]
        co = [els[v] for v in comp if not isinstance(els[v], Face)]
        best = None
        planes = [(f.n, f.d) for f in cf]
        for o in co:
            for ax in range(3):
                for val in (o.lo[ax], o.hi[ax]):
                    n = np.zeros(3); n[ax] = 1; planes.append((n, val))
        for n, d in planes:
            sp = fr = bk = 0
            for f in faces:
                k = f.side(n, d); sp += k == 'S'; fr += k == 'F'; bk += k == 'B'
            ost = sum(o.side(n, d) == 'S' for o in objs)
            # progress: plane must split the component
            # an object on the plane ('S' or 'C') goes to the side of its centre (partition): count it there, else a
            # plane that only touches a box edge looks like progress and the depth runs out (P38: 358-face cycle)
            cs = [(k if isinstance(e, Face) or k in 'FB' or not STRICT_PROGRESS else
                   'F' if np.dot((e.lo + e.hi) / 2, n) - d >= 0 else 'B') for e in (els[v] for v in comp) for k in [e.side(n, d)]]
            if not (any(k in 'FS' for k in cs) and any(k in 'BS' for k in cs)) and not any(k == 'C' for k in cs): continue
            score = sp * 10 + ost * 30 + abs(fr - bk) * 0.05
            if best is None or score < best[0]: best = (score, n, d)
        if best is None: print("WARNING: draw-order cycle with no splitting plane", [len(c) for c in big][:6])
        if best is None: return ('list', [els[v] for c in comps for v in (sorted(c, key=lambda v: els[v].d if isinstance(els[v], Face) else -1e9) if len(c) > 1 else c)])
        _, n, d = best
        B, OB, F, OF, coF, coB = s.partition(faces, objs, n, d)
        return ('node', n, d, s.build(B, OB, depth+1), s.build(F, OF, depth+1), coF, coB)

    def _forced(s, faces, objs, planes):
        """BF109F4_10: forced root planes, each applied to the back side of the one before (hinge planes)."""
        if not planes: return s.build(faces, objs, 1)
        n, d = np.array(planes[0][0], float), float(planes[0][1])
        B, OB, F, OF, coF, coB = s.partition(faces, objs, n, d)
        return ('node', n, d, s._forced(B, OB, planes[1:]), s.build(F, OF, 1), coF, coB)

    def partition(s, faces, objs, n, d):
        F, B, coF, coB = [], [], [], []
        for f in faces:
            k = f.side(n, d)
            if k == 'F': F.append(f)
            elif k == 'B': B.append(f)
            elif k == 'C': (coF if np.dot(f.n, n) > 0 else coB).append(f)
            else:
                a, b = s.split(f, n, d)
                if a: F.append(a)
                if b: B.append(b)
        OF, OB = [], []
        for o in objs:
            k = o.side(n, d)
            if k == 'F': OF.append(o)
            elif k == 'B': OB.append(o)
            else: (OF if np.dot((o.lo + o.hi) / 2, n) - d >= 0 else OB).append(o)
        return B, OB, F, OF, coF, coB


PlainOrder = DeepOrder        # unpatched class: callers may replace u2_core.DeepOrder for the main tree


class Tree:
    def __init__(s, V): s.V = V

    def emit(s, a, t):
        if t[0] == 'list':
            for e in t[1]:
                if isinstance(e, Face): s.face(a, e)
                else: e.emit(a)
            return
        if t[0] == 'leaf': return
        _, n, d, A, Bt, coF, coB = t
        la, lb, lend = a.new('A'), a.new('B'), a.new('E')
        p = np.array(n) * d
        nn = [int(round(n[0] * 32767)), int(round(n[2] * 32767)), int(round(n[1] * 32767))]
        dd = [-int(round(p[0])), -int(round(p[2])), -int(round(p[1]))]
        if TRAMP:              # big trees: B before the node, A after it, so every rel16 spans one subtree only
            ln = a.new('T'); a.jmp(ln)
            a.label(lb)
            for f in coF: s.face(a, f)
            s.emit(a, Bt); a.ret()
            a.label(ln); a.node3(nn, dd, la, lb); a.jmp(lend)
            a.label(la)
            for f in coB: s.face(a, f)
            s.emit(a, A); a.ret()
            a.label(lend)
            return
        a.node3(nn, dd, la, lb); a.jmp(lend)
        a.label(la)
        for f in coB: s.face(a, f)
        s.emit(a, A); a.ret()
        a.label(lb)
        for f in coF: s.face(a, f)
        s.emit(a, Bt); a.ret()
        a.label(lend)

    def face(s, a, f):
        col, flat = f.col
        if isinstance(col, tuple) and col[0] == 'tex': a.emit(tex_face(f.ids, s.V, f.n, col[1]))
        else: a.emit(fbytes(f.ids, s.V, col, f.n, flat))


def mesh_faces(M, V, smooth_ok=lambda col: True):
    """Mesh -> bsp Faces with (col, flat); a smooth face stays smooth only if all its vertices carry one colour."""
    vcol = {}
    for ids, col, smooth, nrm in M.F:
        for i in ids: vcol.setdefault(i, set()).add(col if not isinstance(col, tuple) else -1)
    faces = []
    for ids, col, smooth, nrm in M.F:
        P = [V[i] for i in ids]
        keep = [k for k in range(len(ids)) if P[k] != P[k - 1]]
        ids = [ids[k] for k in keep]
        if len(set(V[i] for i in ids)) < 3: continue
        flat = (not smooth) or isinstance(col, tuple) or not smooth_ok(col) or any(len(vcol[i]) > 1 for i in ids)
        try: f = Face(ids, [V[i] for i in ids], (col, flat), nrm)
        except Exception: continue
        if not np.isfinite(f.n).all(): continue
        # non-planar polygons (twisted wing panels, rounded vertices) make cycles the painter tree cannot split:
        # triangulate them (fan from the first vertex)
        parts = [ids]
        if len(ids) > 3 and np.abs(np.array([V[i] for i in ids], float) @ f.n - f.d).max() > 0.25:
            parts = [[ids[0], ids[k], ids[k + 1]] for k in range(1, len(ids) - 1)]
        elif THIN_T and len(ids) > 3:     # crash fix at build time: thin corners go concave after FA's rounding
            from sh_crashfix import metric, triangulate
            Pq = np.array([V[i] for i in ids], float)
            if metric(Pq) < THIN_T: parts = [[ids[a_], ids[b_], ids[c_]] for a_, b_, c_ in triangulate(Pq)]
        uvm = dict(zip(ids, col[1])) if isinstance(col, tuple) and col[0] == 'tex' and len(parts) > 1 else None
        for pid in parts:
            if uvm is not None: col = ('tex', [uvm[i] for i in pid])
            if len(set(V[i] for i in pid)) < 3: continue
            try: g = Face(pid, [V[i] for i in pid], (col, flat), nrm)
            except Exception: continue
            if not np.isfinite(g.n).all(): continue
            if nrm is not None and np.dot(g.n, nrm) < 0:
                pid = pid[::-1]
                if uvm is not None: col = ('tex', [uvm[i] for i in pid])
                g = Face(pid, [V[i] for i in pid], (col, flat), nrm)
            g.smooth = smooth
            faces.append(g)
    return faces


def vertex_normals(faces, nV):
    VN = [np.zeros(3) for _ in range(nV)]
    for f in faces:
        if not f.col[1]:
            for i in f.ids: VN[i] += f.n
    for f in faces:
        for i in f.ids:
            if not VN[i].any(): VN[i] = f.n.copy()
    return VN


CONCAVE_TRI = False          # A6A 2026-12-22: triangulate faces the painter-tree splits left concave after rounding


def concave_tri(tree, V):
    """split faces (BSP split pieces) whose ROUNDED corners make a concave polygon (FA flat filler crash rule) into
    triangles; texture uv carried per vertex"""
    from sh_crashfix import triangulate
    n_fix = [0]
    def bad(f):
        if len(f.ids) < 4: return False
        P = np.array([[round(c) for c in V[i]] for i in f.ids], float)
        nn = sum(np.cross(P[k], P[(k + 1) % len(P)]) for k in range(len(P)))
        L = np.linalg.norm(nn)
        if L < 1e-6: return False
        nn /= L
        return min(np.dot(np.cross(P[i] - P[i - 1], P[(i + 1) % len(P)] - P[i]), nn) for i in range(len(P))) < -0.05
    def fix(lst):
        out = []
        for e in lst:
            if isinstance(e, Face) and bad(e):
                P = np.array([[round(c) for c in V[i]] for i in e.ids], float)
                for a_, b_, c_ in triangulate(P):
                    pid = [e.ids[a_], e.ids[b_], e.ids[c_]]
                    cc = e.col
                    if isinstance(e.col, tuple) and len(e.col) == 2 and isinstance(e.col[0], tuple) and e.col[0] and e.col[0][0] == 'tex':
                        uvm = dict(zip(e.ids, e.col[0][1])); cc = (('tex', [uvm[i] for i in pid]),) + e.col[1:]
                    try: g = Face(pid, [V[i] for i in pid], cc, e.n)
                    except Exception: continue
                    if np.isfinite(g.n).all(): out.append(g)
                n_fix[0] += 1
            else: out.append(e)
        lst[:] = out
    def walk(t):
        if t[0] == 'list': fix(t[1]); return
        if t[0] == 'leaf': return
        if t[0] != 'node': return
        fix(t[5]); fix(t[6]); walk(t[3]); walk(t[4])
    walk(tree)
    print('concave split faces triangulated:', n_fix[0])


def shift_tree(t, b):
    seen = set()
    def fx(f):
        if id(f) in seen: return
        seen.add(id(f)); f.ids = [i + b for i in f.ids]
    def walk(t):
        if t[0] == 'list':
            for e in t[1]:
                if isinstance(e, Face): fx(e)
            return
        if t[0] == 'leaf': return
        for f in t[5] + t[6]: fx(f)
        walk(t[3]); walk(t[4])
    walk(t)


# ------------------------------------------------------------------ parts and discs
THIN_T = 0.0                 # > 0: triangulate 4+ corner faces with a corner < THIN_T units off its neighbours' line
TRAMP = False                # True: node skip-jumps hop over each subtree separately (big trees)
PARTS_FIRST = set()          # part names emitted before the main tree (ww2auto: C4 rel16 range)
PRE_PART = {}                # {part name: fn(a)}: bytecode emitted just before that part (A6A: out-of-line store stubs)


class Gear:
    """A retracting gear part: mesh in its own frame (pivot at origin, x right, y fwd, z up), drawn by C4 at
    pos while _PLgearDown == 1; the C4 angle `field` (0x08 heading, 0x0A pitch, 0x0C roll) = _PLgearPos >> 1
    (negated if neg): 0 down .. 16383 (90 deg) up."""
    def __init__(s, name, M, pos, field=0x0A, neg=False, shift=1, var='GEARDOWN', anim=True):
        s.name, s.M, s.pos, s.field, s.neg, s.shift = name, M, tuple(int(round(v)) for v in pos), field, neg, shift
        s.var, s.anim = var, anim      # anim=False: a static part drawn while `var` != 0 (e.g. var='AB' for a flame)


class Disc:
    """Animated textured disc (propeller / rotor): 4 corners (mesh coords), normal, frames [(u0, v0, size)]."""
    def __init__(s, name, corners, nrm, frames):
        s.name, s.corners, s.nrm, s.frames = name, corners, nrm, frames


def build(donor, out, M, gears=(), discs=(), pic_name=None, pic_src=None, pic_out=None, grow=0x3000, smooth_ok=lambda c: True,
          ground=None):
    d = bytearray(open(donor, 'rb').read())
    d = bytearray(grow_vas(d, grow))
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    H, _ = hdr.parse(donor)                                    # CODE offsets do not move with grow_vas
    d0, _, secs0, code0, c0 = load(donor)
    th = {v: k for k, v in thunks(d0, secs0, code0, c0).items()}
    R0, R1 = H['r0'], H['trailer']
    VARS = {'GEARDOWN': th['_PLgearDown'], 'GEARPOS': th['_PLgearPos'], 'RESUME': th['do_start_interp']}
    if '_PLafterBurner' in th: VARS['AB'] = th['_PLafterBurner']
    if '_PLrudder' in th: VARS['RUDDER'] = th['_PLrudder']             # M.33 rudder part (-1 / 0 / 1)
    if '_PLleftFlap' in th: VARS['LFLAP'] = th['_PLleftFlap']          # ww2auto FLAP (Kuoyi 2026-12-17, F86F)
    if '_PLrightFlap' in th: VARS['RFLAP'] = th['_PLrightFlap']
    if '_PLbayOpen' in th: VARS['BAYOPEN'] = th['_PLbayOpen']          # ww2auto BAY (Kuoyi 2026-12-21, YF-23)
    if '_PLbayDoorPos' in th: VARS['BAYPOS'] = th['_PLbayDoorPos']

    # disc vertices in the main buffer
    dv = {}
    for D in discs: dv[D.name] = [M.add(p) for p in D.corners]
    V = [tuple(int(round(x)) for x in p) for p in M.V]
    faces = mesh_faces(M, V, smooth_ok)
    VN = [list(n) for n in vertex_normals(faces, len(V))]
    vcol = {}
    for f in faces:
        for i in f.ids:
            if not isinstance(f.col[0], tuple): vcol.setdefault(i, f.col[0])

    def add_vertex(p, i, j, t):
        V.append(tuple(int(round(x)) for x in p))
        VN.append(list((1 - t) * np.array(VN[i]) + t * np.array(VN[j]))); vcol[len(V) - 1] = vcol.get(i, 150)
        return len(V) - 1

    # gear parts: own buffers (shared slots after the main buffer)
    part_data = {}
    for G in gears:
        if getattr(G, 'flame', None):                      # SR-71: F-14 style animated flame part (sr_flame)
            import sr_flame
            PV = sr_flame.flame_cross(*G.flame); P = np.array(PV, float)
            part_data[G.name] = dict(G=G, PV=PV, pvn=[], pt=None, pcol={}, lo=P.min(0), hi=P.max(0), flame=True)
            continue
        PV = [tuple(int(round(x)) for x in p) for p in G.M.V]
        pf = mesh_faces(G.M, PV, smooth_ok)
        pvn = [np.array(n) for n in vertex_normals(pf, len(PV))]
        pcol = {}
        for f in pf:
            for i in f.ids:
                if not isinstance(f.col[0], tuple): pcol.setdefault(i, f.col[0])
        def addv(p, i, j, t, PV=PV, pvn=pvn, pcol=pcol):
            PV.append(tuple(int(round(x)) for x in p)); pvn.append((1 - t) * pvn[i] + t * pvn[j]); pcol[len(PV) - 1] = pcol.get(i, 150)
            return len(PV) - 1
        wobjs = []
        for wk, wh in enumerate(getattr(G, 'wheels', ())):
            (wx, wy, wz, kind), cam = wh[:4], (wh[4] if len(wh) > 4 else 0)
            r, hw = WHEELS[kind]; c_ = np.array([wx, wy, wz], float)
            def we(a, c_=c_, kind=kind, cam=cam, nm='cam_%s_%d' % (G.name, wk)):
                pos = (int(round(c_[0])), int(round(c_[2])), int(round(c_[1])))
                if cam:                            # BF109F4_7: cambered wheel = static C4 roll, spin C4 nested inside
                    CAMBER[nm] = kind
                    a.c4(pos, (0, 0, cam), nm)
                else: emit_spin_c4(a, pos, 'wheel_' + kind)
            wobjs.append(Obj('wheel', c_ - [hw + 0.3, r + 0.3, r + 0.3], c_ + [hw + 0.3, r + 0.3, r + 0.3], we))
        pt = DeepOrder(PV, addv).build(pf, wobjs)
        P = np.array(PV, float)
        part_data[G.name] = dict(G=G, PV=PV, pvn=pvn, pt=pt, pcol=pcol, lo=P.min(0), hi=P.max(0))

    objs = []; FIRST_UP = []
    for G in gears:
        pdat = part_data[G.name]; px, py, pz = G.pos
        if getattr(G, 'emit_fn', None):                    # M.33: the caller draws the part itself (e.g. prop stop)
            lo, hi = pdat['lo'] + G.pos, pdat['hi'] + G.pos
            if getattr(G, 'obox', None) is not None:    # ww2auto VTAIL / BAY: ordering box in model units (rolled parts)
                lo, hi = np.array(G.obox[0], float), np.array(G.obox[1], float)
            if getattr(G, 'oclip', None) is not None:   # BF109F4_10: clip the ordering box (axis, lo, hi)
                ax, a0, a1 = G.oclip; lo, hi = lo.copy(), hi.copy(); lo[ax] = max(lo[ax], a0); hi[ax] = min(hi[ax], a1)
            if getattr(G, 'first_if_up', None) is not None:    # ww2auto hook 2026-12-14: outside the tree, like the tail wheel
                FIRST_UP.append((G.first_if_up, Obj('part_' + G.name, lo, hi, G.emit_fn))); continue
            objs.append(Obj('part_' + G.name, lo, hi, G.emit_fn)); continue
        def e(a, G=G):
            ops = SAR(G.shift) + (NEG if G.neg else b'')
            if G.var == 'POGO':
                pogo_cond(a, lambda: a.c4((G.pos[0], G.pos[2], G.pos[1]), (0, 0, 0), 'part_' + G.name))
                return
            if not G.anim:
                a.cond(G.var, 'RESUME', lambda: a.c4((G.pos[0], G.pos[2], G.pos[1]), (0, 0, 0), 'part_' + G.name))
                return
            a.cond(G.var, 'RESUME', lambda: a.patch_c4('GEARPOS', G.field, ops, 'RESUME',
                                                         lambda: a.c4((G.pos[0], G.pos[2], G.pos[1]), (0, 0, 0), 'part_' + G.name)))
        lo, hi = pdat['lo'] + G.pos, pdat['hi'] + G.pos
        if getattr(G, 'obox', None) is not None:       # BF109F4_9: ordering box (lo, hi) in world units
            lo, hi = np.array(G.obox[0], float), np.array(G.obox[1], float)
        if getattr(G, 'first_if_up', None) is not None:   # BF109F4_9: drawn outside the tree (6C on eye height)
            FIRST_UP.append((G.first_if_up, Obj('gear_' + G.name, lo, hi, e))); continue
        objs.append(Obj('gear_' + G.name, lo, hi, e))
    for D in discs:
        ids = dv[D.name]; Pc = np.array([M.V[i] for i in ids])
        def e(a, D=D, ids=ids):
            for sgn in (1, -1):
                n = np.array(D.nrm, float) * sgn
                q = list(ids); flip = np.dot(Face(q, [V[i] for i in q], 0).n, n) < 0
                if flip: q = q[::-1]
                labs = [a.new('F') for _ in D.frames]
                a.emit(struct.pack('<BBH', 0x40, 0, len(D.frames)))
                for L in labs: a.rel16(L, -2)
                L_next = a.new('N')
                for L, (u0, v0, sz) in zip(labs, D.frames):
                    a.label(L)
                    uv = [(u0 + sz - 1, v0), (u0, v0), (u0, v0 + sz - 1), (u0 + sz - 1, v0 + sz - 1)]
                    if flip: uv = uv[::-1]
                    a.emit(tex_face(q, V, n, uv))
                    a.emit(b'\x48\x00'); a.rel16(L_next)
                a.label(L_next)
        lo = Pc.min(0) - 0.4; hi = Pc.max(0) + 0.4
        objs.append(Obj(D.name, lo, hi, e))

    # BF109F4_10: hinge groups: a fixed surface (faces whose vertices all lie in vpos) and its moving C4 part are
    # one object, ordered by the hinge plane (fixed side = front of (n, d)).  Left in the tree, the part's box made
    # cycles with the fixed surface's edge walls and the rudder was drawn over the fin from the front.
    for gname, vpos, pname, gn, gd, *cap in GROUPS:
        pre = GROUP_PRE.get(gname)                           # BF109F4_12: fixed faces always drawn before the part
        pf = [f for f in faces if pre and all(V[i] in pre for i in f.ids)]
        pi_ = set(map(id, pf)); faces = [f for f in faces if id(f) not in pi_]
        gf = [f for f in faces if vpos and all(V[i] in vpos for i in f.ids)]
        gi = set(map(id, gf)); faces = [f for f in faces if id(f) not in gi]
        # cap: fixed faces on the part's side drawn right after the part (M33_6 fin cap over the rudder top)
        cf = [f for f in faces if cap and all(V[i] in cap[0] for i in f.ids)]
        ci = set(map(id, cf)); faces = [f for f in faces if id(f) not in ci]
        po = [o for o in objs if o.name == 'part_' + pname]; objs = [o for o in objs if o.name != 'part_' + pname]
        if gf:
            sub = PlainOrder(V, add_vertex).build(gf, [])      # not a subclass hook (bf109 CockpitOrder)
            node = ('node', np.array(gn, float), float(gd), ('list', pf + po + cf), sub, [], [])
        else: node = ('list', pf + po + cf)                     # part + its cap only, ordered by the forced planes
        Pg = np.array([V[i] for f in gf + cf + pf for i in f.ids], float)
        lo = np.minimum(Pg.min(0), po[0].lo); hi = np.maximum(Pg.max(0), po[0].hi)
        if not gf:                                           # the part side of the hinge plane only
            g = np.array(gn, float); ax = int(np.argmax(np.abs(g)))
            if g[ax] > 0: hi[ax] = min(hi[ax], gd - 0.05)
            else: lo[ax] = max(lo[ax], -gd + 0.05)
        if GROUP_ZMIN.get(gname) is not None: lo[2] = max(lo[2], GROUP_ZMIN[gname])   # ordering box above the body
        objs.append(Obj('grp_' + gname, lo, hi, lambda a, node=node: Tree(V).emit(a, node)))
        print('group', gname, len(gf), 'faces +', pname, '+', len(pf), 'pre')
    B = DeepOrder(V, add_vertex); B.force = list(FORCE)
    tree = B.build(faces, objs)
    if CONCAVE_TRI: concave_tri(tree, V)
    nn, nf = count(tree)
    base = len(V)
    for k, pd in part_data.items():
        if pd['pt'] is not None: shift_tree(pd['pt'], base)
    nslots = base + (max(len(pd['PV']) for pd in part_data.values()) if part_data else 0)
    WBASE = nslots
    WV = {k: wheel_verts(*v) for k, v in WHEELS.items()}
    if WV: nslots += max(len(v) for v in WV.values())
    BBASE = nslots                                     # BF109F4_8: cambered tread bands (static, in the camber part)
    if CAMBER_BAND and WV: nslots += max(len(v) for v in WV.values())
    print(f'main: {nn} plane nodes, {nf} faces, {B.splits} splits, {len(V)} vertices; slots {nslots}')
    if nslots > 880: sys.exit('too many vertex slots')

    allP = np.array(V[:base] + [tuple(np.array(v) + pd['G'].pos) for pd in part_data.values() for v in pd['PV']], float)
    ext = np.abs(allP).max(0)                                   # (x, fwd, up)
    EXT = (int(ext[0] * 2.3) + 4, int(ext[2] * 2.3) + 4, int(ext[1] * 2.3) + 4)     # (x, up, fwd)
    part_hdr = PART_HDR_PREFIX + struct.pack('<3H', *EXT)

    def assemble(delta):
        PRE_PART.clear()                            # refilled by the tree's emit_fns on every pass
        a = Asm(R0)
        for k, v in VARS.items(): a.ext[k] = v + delta
        a.emit(struct.pack('<BBHH', 0x82, 0, len(V), 0))
        for v in V: a.emit(struct.pack('<hhh', *v))
        for i, n in enumerate(VN):
            n = np.array([n[0], n[2], n[1]]); L = np.linalg.norm(n) or 1
            a.emit(struct.pack('<BHBbbb', 0xF6, i, vcol.get(i, 150) & 0xFF, *[int(round(x * 127 / L)) for x in n]))
        a.emit(b'\x38'); a.rel16('AFTER_TRL')
        a.label('TRL'); a.emit(bytes(c[R1:R1 + 18]))
        a.label('RET1E'); a.emit(b'\x1e\x1e')
        a.label('AFTER_TRL')
        if FIRST_UP:
            # eye up >= val: these objects first, then the model (seen from above they lie under it); else the
            # model first.  6C runs both branches, only the order depends on the eye.
            val, LA, LB = int(FIRST_UP[0][0]), a.new('FU'), a.new('FT')
            a.emit(struct.pack('<BBHh', 0x6C, 0, 0x0A, val)); a.rel16(LA); a.rel16(LB)
            a.ret()
            a.label(LA)
            for _, o in FIRST_UP: o.emit(a)
            a.ret()
            a.label(LB)
        def emit_part(k, pd):
            if k in PRE_PART: PRE_PART[k](a)
            _p0 = a.here(); _emit_part(k, pd)
            if os.environ.get('U2_TREE_SIZE'): print('part bytes', k, a.here() - _p0)
        def _emit_part(k, pd):
            a.emit(part_hdr)
            a.label('part_' + k)
            if pd.get('flame'):
                import sr_flame
                sr_flame.emit_flame(sys.modules[__name__], a, *pd['G'].flame, base); return
            a.emit(struct.pack('<BBHH', 0x82, 0, len(pd['PV']), base * 8))
            for v in pd['PV']: a.emit(struct.pack('<hhh', *v))
            for i, n in enumerate(pd['pvn']):
                n = np.array([n[0], n[2], n[1]]); L = np.linalg.norm(n) or 1
                a.emit(struct.pack('<BHBbbb', 0xF6, base + i, pd['pcol'].get(i, 150) & 0xFF, *[int(round(x * 127 / L)) for x in n]))
            GV = {i + base: v for i, v in enumerate(pd['PV'])}
            Tree(GV).emit(a, pd['pt'])
            a.ret()
        def emit_wheel(k, wv):
            a.emit(part_hdr)
            a.label('wheel_' + k)
            a.emit(struct.pack('<BBHH', 0x82, 0, len(wv), WBASE * 8))
            for v in wv: a.emit(struct.pack('<hhh', *v))
            a.emit(wheel_faces(wv, WBASE, HUB_UV[k] if isinstance(HUB_UV, dict) else HUB_UV))
            a.ret()
        _bf = [x for x in os.environ.get('WW2_PARTS_BEHIND', '').split(',') if x]   # A6A: kept next to the tree
        first = sorted([k for k in part_data if k in PARTS_FIRST], key=lambda k: k in _bf)   # (front: last)
        wfirst = [k for k in WV if 'wheel_' + k in PARTS_FIRST]
        if first or wfirst:                         # parts referenced early in a big tree (rel16 C4 range)
            # A6A 2026-12-22: chain the hop every few parts (one rel16 jump over > 32 KB of parts overflows)
            items = [(emit_part, k, part_data[k]) for k in first] + [(emit_wheel, k, WV[k]) for k in wfirst]
            LP = a.new('PF'); a.emit(b'\x38'); a.rel16(LP); g0 = a.here()
            for fn, k, d in items:
                if a.here() - g0 > 24000:
                    a.label(LP); LP = a.new('PF'); a.emit(b'\x38'); a.rel16(LP); g0 = a.here()
                fn(k, d)
            a.label(LP)
        _t0 = a.here(); Tree(V).emit(a, tree)
        a.ret()
        if os.environ.get('U2_TREE_SIZE'): print('tree bytes', a.here() - _t0)
        for k, pd in sorted(part_data.items(), key=lambda kv: _bf.index(kv[0]) if kv[0] in _bf else len(_bf)):   # (behind: first, in order)
            if k not in PARTS_FIRST: emit_part(k, pd)
        for nm, kind in sorted(CAMBER.items()):
            a.emit(part_hdr)
            a.label(nm)
            if CAMBER_BAND:                                  # tread band axis-aligned in the cambered frame
                wv = WV[kind]
                a.emit(struct.pack('<BBHH', 0x82, 0, len(wv), BBASE * 8))
                for v in wv: a.emit(struct.pack('<hhh', *v))
                a.emit(band_faces(wv, BBASE, CAMBER_BAND))
            emit_spin_c4(a, (0, 0, 0), 'wheel_' + kind)
            a.ret()
        for k, wv in WV.items():
            if 'wheel_' + k not in PARTS_FIRST: emit_wheel(k, wv)
        while a.here() % 4: a.emit(b'\x00')
        a.label('SPIN_TBL'); a.emit(bytes(SPIN_TBL_SIZE))
        out_b, rel = a.link(); labels.update(a.labels)
        return out_b, rel

    labels = {}
    blob, _ = assemble(0)
    delta = len(blob) - (R1 - R0)
    blob, relocs = assemble(delta)
    nc = bytearray(c[:R0] + blob + c[R1:])
    T = R1 + delta                                             # the trailer, moved
    assert nc[T + 18:T + 27] == bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]), 'trailer not before the signature'
    T = labels['TRL']                                          # SR-71: trailer copy near the start (CODE > 32 KB)
    for p in (H['f2'],):
        assert 0x12 + struct.unpack_from('<h', c, p)[0] == R1
        struct.pack_into('<h', nc, p, T - (p + 2))
    print('CODE', len(nc), 'trailer copy at', hex(T))
    tgt = H['e2'] if H['e2'] is not None else R0
    for p in H['c8']: struct.pack_into('<h', nc, p, tgt - (p + 2))
    if H['a6']: struct.pack_into('<h', nc, H['a6'], labels['RET1E'] - (H['a6'] + 2))
    if pic_name and H['e2'] is not None:
        nm = pic_name.encode(); assert len(nm) <= 13
        nc[H['e2'] + 2:H['e2'] + 16] = nm + b'\0' * (14 - len(nm))
    # header radius / EXT, trailer radius + bbox
    R = int(np.ceil(1.15 * np.linalg.norm(allP, axis=1).max()))
    struct.pack_into('<H', nc, 4, R)
    struct.pack_into('<3H', nc, 8, *EXT)
    gz = ground if ground is not None else int(np.floor(allP[:, 2].min()))
    bb = [int(allP[:, 0].min()), int(allP[:, 0].max()), gz, int(np.ceil(allP[:, 2].max())), int(allP[:, 1].min()), int(allP[:, 1].max())]
    struct.pack_into('<i', nc, T, R); struct.pack_into('<6h', nc, T + 4, *bb)
    room = nxt - code['va']
    print(f'high LOD {R1 - R0} -> {len(blob)} bytes ({delta:+d}); CODE {len(nc)} / room {room}; radius {R} EXT {EXT} bbox {bb}')
    if len(nc) > room: sys.exit('CODE does not fit')
    if len(nc) > 0x7F00: print('WARNING: CODE over 32 KB')

    outb = rebuild(d, pe, secs, code, nc, delta, relocs, R0, R1)
    assert len(outb) < 65536, len(outb)
    open(out, 'wb').write(outb)
    print(f'{out}: {len(outb)} bytes')
    return dict(V=V, slots=nslots, labels=labels)


# ------------------------------------------------------------------ spinning wheels (F-14 method)
import keystone
KS = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)
FORCE = []                  # forced root planes of the main tree ((n, d), each on the back side of the previous)
GROUP_ZMIN = {}             # group name -> lowest z of its ordering box (part of the fin sits inside the fuselage)
GROUP_PRE = {}              # group name -> rounded positions of fixed faces drawn before the part (bay end walls)
GROUPS = []                 # (name, set of rounded vertex positions, part name, plane normal, plane d): see build
CAMBER_BAND = 0             # tyre colour: draw the tread band of a cambered wheel inside its camber part (0 = no)
CAMBER = {}                 # nested camber part name -> wheel kind (filled while the tree is emitted)
WHEELS = {}                 # kind -> (radius, half width) in SH units; set by the aircraft script
HUB_UV = (0, 0, 32)         # (u0, v0, size) or {kind: (u0, v0, size)} of the round hub texture in the PIC (0xFF outside the circle)
REV_PER_S, VMAX = 2, 304    # f14_gear.py: 2 rev/s at 180 kts (304 ft/s), no spin above
POGO_FT_S = 236             # pogo wheels drawn below 140 kts (Kuoyi, U2DR_7; was 100 ft/s ~60 kts)
NG = 8                      # hub disc = octagon
SPIN_TBL_SIZE = 32 * 8      # wheel table; M.33 uses a bigger one for its propeller state


def wheel_verts(r, hw):
    """two octagons at x = -hw and +hw (axle along x, centre at the origin); the circle of radius r is inscribed."""
    R = r / np.cos(np.pi / NG)
    out = []
    for x in (-hw, hw):
        for k in range(NG):
            t = 2 * np.pi * (k + 0.5) / NG
            out.append((int(round(x)), int(round(R * np.cos(t))), int(round(R * np.sin(t)))))
    return out


def band_faces(wv, base, col):
    """tread band of the octagon prism from wheel_verts: NG flat quads, outward normals, FA winding."""
    blk = bytearray(); V = {base + i: v for i, v in enumerate(wv)}
    for k in range(NG):
        k1 = (k + 1) % NG
        q = [base + k, base + k1, base + NG + k1, base + NG + k]
        P = np.array([V[i] for i in q], float)
        t = 2 * np.pi * (k + 1) / NG
        n = np.array([0.0, np.cos(t), np.sin(t)])
        nw = sum(np.cross(P[j], P[(j + 1) % 4]) for j in range(4))
        if np.dot(nw, n) > 0: q = q[::-1]
        blk += fbytes(q, V, col, n, True)
    return bytes(blk)


def wheel_faces(wv, base, hub=None):
    """outward hub disc on each side; UV = the octagon's corners on the hub texture (circle inscribed)."""
    u0, v0, sz = hub or HUB_UV; c = (sz - 1) / 2.0; Rt = c / np.cos(np.pi / NG)
    blk = bytearray(); V = {base + i: v for i, v in enumerate(wv)}
    for side, sgn in ((0, -1), (1, 1)):
        ids = list(range(side * NG, side * NG + NG))
        uv = []
        for k in ids:
            t = 2 * np.pi * ((k % NG) + 0.5) / NG
            uv.append((int(round(u0 + c + Rt * np.cos(t) * 0.999)), int(round(v0 + c - Rt * np.sin(t) * 0.999))))
        q = [base + i for i in ids]
        P = np.array([wv[i] for i in ids], float)
        n0 = np.cross(P[1] - P[0], P[2] - P[0])
        # U2DR_5: FA winding = sum PxP points INWARD (bsp.Face, f14_nose.normal_point).  v1-v4 had it the other way,
        # so FA culled each hub disc when it faced the eye (main wheels looked hollow)
        if np.sign(n0[0]) == sgn: q, uv = q[::-1], uv[::-1]
        b = bytearray(tex_face(q, V, (sgn, 0, 0), uv))
        struct.pack_into('<H', b, 1, struct.unpack_from('<H', b, 1)[0] | 0x10)      # 0xFF = transparent
        blk += b
    return bytes(blk)


def _x86(src):
    return bytes(KS.asm(src, 0)[0])


def emit_spin_c4(a, pos, target):
    """F0: advance this object's wheel angle (f14_gear.spin_x86) and store it in the pitch of the C4 that follows."""
    P0 = a.here(); nb = 0
    k = round(65536 * REV_PER_S / VMAX / 1000 * 1024)
    for _ in range(6):
        nxt_at = P0 + 2 + 7
        c4_at = P0 + 2 + nb + 11
        body = _x86(f"""
            pushfd
            pushad
            call nxt
        nxt:
            pop ebx
            movzx ecx, word ptr [0x580bec]
            mov esi, dword ptr [ecx*4 + 0x553848]
            mov ebp, dword ptr [esi + 0x34]
            sar ebp, 8
            jns pos
            neg ebp
        pos:
            cmp ebp, {VMAX}
            jbe slow
            xor ebp, ebp
        slow:
            mov edi, ecx
            and edi, 31
            lea edi, [edi*8 + 0x12345678]
            push ecx
            call dword ptr [0x593758]
            pop ecx
            cmp word ptr [edi], cx
            je same
            mov word ptr [edi], cx
            mov dword ptr [edi + 4], eax
        same:
            mov edx, eax
            sub edx, dword ptr [edi + 4]
            mov dword ptr [edi + 4], eax
            cmp edx, 200
            jbe dtok
            xor edx, edx
        dtok:
            imul edx, ebp
            imul edx, edx, {k}
            shr edx, 10
            mov ax, word ptr [edi + 2]
            sub ax, dx
            mov word ptr [edi + 2], ax
            mov word ptr [ebx + {c4_at + 0x0A - nxt_at}], ax
            popad
            popfd
        """)
        if len(body) == nb: break
        nb = len(body)
    else: raise SystemExit('spin x86 size did not settle')
    assert body[2] == 0xE8
    t = body.find(struct.pack('<I', 0x12345678)); assert t > 0 and body.count(struct.pack('<I', 0x12345678)) == 1
    a.emit(b'\xF0\x00'); st = len(a.b); a.emit(body)
    a.abs.append((st + t, 'SPIN_TBL', 0))
    L = a.new('W'); a.f0_resume(L, 'RESUME'); a.label(L)
    assert a.here() == c4_at
    a.c4(pos, (0, 0, 0), target)


def pogo_cond(a, then_fn):
    """if _PLgearDown == 1 and |speed| < POGO_FT_S: then_fn bytecode."""
    L_then, L_else, L_end = a.new(), a.new(), a.new()
    a.emit(b'\xF0\x00\x66\x83\x3D'); a.abs32('GEARDOWN'); a.emit(b'\x01')
    a.emit(b'\x0F\x85'); a.rel32_to(L_else)                       # jne else
    a.emit(_x86(f"""
        push eax
        push ecx
        movzx ecx, word ptr [0x580bec]
        mov ecx, dword ptr [ecx*4 + 0x553848]
        mov eax, dword ptr [ecx + 0x34]
        sar eax, 8
        jns p
        neg eax
    p:
        cmp eax, {POGO_FT_S}
        pop ecx
        pop eax
    """))
    a.emit(b'\x0F\x83'); a.rel32_to(L_else)                       # jae else (flags from cmp survive the pops)
    a.f0_resume(L_then, 'RESUME')
    a.label(L_then); then_fn()
    a.emit(b'\xF0\x00'); a.label(L_else); a.f0_resume(L_end, 'RESUME')
    a.label(L_end)


def rebuild(d, pe, secs, code, nc, delta, new_relocs, R0, R1):
    """f14_glb.rebuild, but relocations pointing into the replaced region (unreachable donor LOD code) are
    dropped instead of fatal."""
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5; rva, rsz = struct.unpack_from('<II', d, rdir)
    ents, p = [], rel['ro'] + (rva - rel['va'])
    while p < rel['ro'] + (rva - rel['va']) + rsz:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: ents.append(page + (e & 0xFFF))
        p += sz
    cva = code['va']; out_r = []
    for r in ents:
        off = r - cva
        if not 0 <= off < code['vs']: out_r.append(r); continue
        if R0 <= off < R1: continue
        if off >= R1: off += delta
        val = struct.unpack_from('<I', nc, off)[0] - cva
        if R0 <= val < R1: continue
        if R1 <= val < code['vs']: struct.pack_into('<I', nc, off, val + delta + cva)
        out_r.append(off + cva)
    out_r += [o + cva for o in new_relocs]
    tbl = bytearray(); pages = {}
    for r in sorted(out_r): pages.setdefault(r & ~0xFFF, []).append((3 << 12) | (r & 0xFFF))
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    if len(tbl) > rel['rs']: sys.exit('reloc table too big')
    falign = struct.unpack_from('<I', d, pe + 24 + 36)[0]
    new_rs = (len(nc) + falign - 1) // falign * falign
    shift = new_rs - code['rs']
    out = bytearray(d[:code['ro']]) + nc + b'\x00' * (new_rs - len(nc))
    for s in sorted(secs, key=lambda s: s['ro']):
        if s['ro'] > code['ro']: out += d[s['ro']:s['ro'] + s['rs']]
    out += d[max(s['ro'] + s['rs'] for s in secs):]
    struct.pack_into('<I', out, code['hdr'] + 8, len(nc)); struct.pack_into('<I', out, code['hdr'] + 16, new_rs)
    for s in secs:
        if s['ro'] > code['ro']: struct.pack_into('<I', out, s['hdr'] + 20, s['ro'] + shift)
    soc = struct.unpack_from('<I', out, pe + 24 + 4)[0]; struct.pack_into('<I', out, pe + 24 + 4, soc + shift)
    rel_ro = rel['ro'] + shift + (rva - rel['va'])
    out[rel_ro:rel_ro + rel['rs']] = b'\x00' * rel['rs']
    out[rel_ro:rel_ro + len(tbl)] = tbl
    struct.pack_into('<I', out, rdir + 4, len(tbl))
    return bytes(out)
