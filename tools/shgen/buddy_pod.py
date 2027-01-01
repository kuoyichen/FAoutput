#!/usr/bin/env python3
"""US Navy buddy refueling pod (D-704 / ARS 31-301 style) for any aircraft SH whose stores come from f18_stores.py
(Kuoyi 2026-12-27: "製作美國海軍伙伴加油莢艙 ... 拉出軟管的行為也跟 KC130 完全相同").

The pod is a store: BUDDY.GAS (class 8 tank, first name "Buddy Refuel Pod").  FA draws no stores itself, so the
aircraft's own SH does it:
  * The f18_stores SUB would draw a .GAS on the centreline slot as a drop tank.  Its `cmp byte [esi],8; je TANK`
    becomes a jmp to a check here: a .GAS whose name starts "Budd" returns the empty kind (no tank drawn).
  * The main draw root `12 00 X` (gosub the f18_stores chain) becomes `F0` -> x86 in the new block.  The x86 looks at
    the drawn aircraft's station ST; when it holds BUDDY.GAS it runs the KC-130 hose logic (kc130_refuel.py, one hose
    on the centreline instead of two wing pods) and resumes at ON (plane + pod + hose, sorted above/below the pod top),
    else at OFF (plane only).  Both end with an F0 that resumes at the original root continuation (root + 14): the
    block sits past the i16 reach of the root, x86 has no such limit.
  * Pod: tank-like body, small RAT propeller on the nose, flat tail (dark cap) the hose comes out of.  It turns green
    (unlit) while a plane is refueling, like the KC-130 pods.
  * Hose and drogue = the KC-130 part (8-segment hanging hose, drogue tracks the player's nose, contact limits,
    50 lb/s, " Start Refueling" / " Plane Re-Fueled"); all lengths are kept in feet, so the hose behaves the same as on
    the KC-130 whatever the SH scale (1 vertex unit = 2^(shift-8) ft).
Usage: python3 buddy_pod.py IN.SH OUT.SH --st 2 --at 0,-11,-6 [--preview PREVIEW.SH]
  * Flow-root SHs (A-6 / A-7 after a7_fold: root = `F0 push FOLD push thunk ret`, the fold block draws the plane and
    jumps back to root + 18): root -> PRE (main x86) -> plane, or pod then plane (eye above the pod top, word 0x51cdac);
    the fold block's jump back goes to POST, which draws the pod after the plane when FLAG says so, then root + 18.
  * The x86 runs only when the main LOD is drawn: if the object was not drawn for > 1 s the hose state is reset to
    stowed, so it reels out / in at the KC-130 rate instead of popping in at its old length.
  --st = PT hardpoint (station) index of the centreline pod, --at = x, store top (up), centre fwd of that slot.
"""
import argparse, math, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections, insert_blocks, main_lod
from kc135_refuel import Mesh, node, check_relocs, F_LIT, F_GLOW
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
NAME4 = b'Budd'

# ---- KC-130 behaviour, in feet (kc130_refuel.py KC130-6, approved 2026-11-23)
APP_BACK, APP_SIDE, APP_DOWN, APP_UP = 3000, 1000, 1200, 200
GROUND_AGL_FT = 60             # tanker AGL ([obj+0x15] - surface [obj+0x2F]) below this = on the runway / deck: no hose or boom (Kuoyi 2026-12-31)
NEAR_L = 660
L_MIN, L_MAX = 24, 600
P_MIN, P_MAX = -5, 50
YAW_LIM, HDG_LIM, SPD_LIM = 35, 20, 60
TRAIL_P, TRAIL_FT, STOW_FT = 8, 360, 2
H_MAX_FT = 600
HOSE_FTS = 160                  # hose reel speed ft/s
STEP = 24                       # angle units per 1/256 s
RATE = 50                       # lb/s
PROBE_FWD = 85.0                # fallback receiver nose (ft) when its SH F2 box can't be read
DEG = 65536 / 360.0
MSG = b' Plane Re-Fueled\0'
MSG_START = b' Start Refueling\0'
SEG = 8
SAG_A = math.tan(math.radians(TRAIL_P)); SAG_B = 0.38


def sag_g(k):
    t = k / SEG
    return int(round((SAG_A * t * (1 - t) + SAG_B * t * (1 - t) ** 2) * 256))


# ---- pod / hose geometry (vertex units)
POD_R = 3
TAIL_IN = 1.4                                    # tail ring inner radius (outer = last POD_ST ring)
POD_ST = [(19, 0), (17, .45), (13, .8), (8, 1), (-13, 1), (-18, .8)]   # (fwd from centre, radius scale); tail flat
HOSE = [(-1, -1), (1, -1), (1, 1), (-1, 1)]      # 2x2 hose
SMALL_R, BIG_R = 2, 4                            # drogue hub / rim
HUB_D, RIM_D, BAND_D = 2, 10, 11
C_POD, C_NOSE, C_DARK, C_HOSE, C_CONE_OUT, C_CONE_IN, C_RIM, C_GREEN = 153, 150, 158, 157, 147, 145, 158, 165
F_LITW, F_NONRM = 0x0461, 0x0401
POD_SLOT, PROP_SLOT, HOSE_SLOT = 700, 750, 760
SPIN_RATE, SPIN_STOP = 197, 256  # RAT roll units per ms (3 turns/s) while moving (f18g_stores, EA-18G ALQ-99)
PROP_F = 0                       # prop disc this far ahead of the pod nose tip


def octo(r):
    e = r * .7071
    return [(round(x), round(u)) for x, u in ((r, 0), (e, e), (0, r), (-e, e), (-r, 0), (-e, -e), (0, -r), (e, -e))]


def newell(P):
    n = [0.0, 0.0, 0.0]
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return n


def face_out(m, idx, centre, col, flags=F_LIT, inward=False, point=None):
    P = [m.v[i - m.slot] for i in idx]
    n = newell(P)
    if not any(n): return b''
    g = [sum(p[t] for p in P) / len(P) for t in range(3)]
    s = sum((g[t] - centre[t]) * n[t] for t in range(3))
    if (s < 0) != inward: n = [-k for k in n]
    return m.face(idx, n, point or P[0], col, flags)


def band(m, r0, r1, centre_fn, col, inward=False):
    out = []
    for i in range(len(r0)):
        j = (i + 1) % len(r0)
        q = list(dict.fromkeys([r0[i], r0[j], r1[j], r1[i]]))
        if len(q) < 3: continue
        P = [m.v[k - m.slot] for k in q]
        out.append(face_out(m, q, centre_fn(sum(p[2] for p in P) / 4), col, inward=inward))
    return out


def widen(f, flags):
    pt = struct.unpack('<3b', f[11:14])
    return bytes(f[:1]) + struct.pack('<H', flags) + bytes(f[3:11]) + struct.pack('<3h', *pt) + bytes(f[14:])


class Cfg:
    def __init__(self, st, at, shift, always=False, split=None):
        self.st = st; self.always = always
        self.split = split          # (nx, nu, d): eye x * nx + eye up * nu > d -> pod before the plane (default up > top)
        self.U = 2.0 ** (shift - 8)
        x, top, fc = at
        self.axis = (x, top - POD_R, fc)
        self.top = top
        self.tail = fc + POD_ST[-1][0]
        self.piv = (x, top - POD_R, self.tail)
        U = self.U
        self.trail = int(TRAIL_FT / U); self.stow = max(1, int(STOW_FT / U)); self.hmax = int(H_MAX_FT / U)
        self.rate_u = int(HOSE_FTS / U)
        self.ft2u256 = int(round(256 / U))
        self.hdr = self.hmax + 40
        self.bound = int(math.sqrt(sum(k * k for k in self.piv))) + self.hmax + BIG_R + BAND_D + 8


def pod_part(cfg):
    """Pod body + RAT, vertex buffer included.  Returns (bytes, [(face offset, colour)] of the body faces)."""
    m = Mesh(POD_SLOT)
    x0, u0, f0 = cfg.axis
    rings = []
    for df, k in POD_ST:
        if k == 0: v = m.vert(x0, u0, f0 + df); rings.append([v] * 8)
        else: rings.append([m.vert(x0 + px, u0 + pu, f0 + df) for px, pu in octo(POD_R * k)])
    ax = lambda f: (x0, u0, f)
    faces, fl = bytearray(), []
    def add(f, col):
        if f: fl.append((len(faces), col)); faces.extend(f)
    for a in range(len(rings) - 1):
        col = C_NOSE if a < 2 else C_POD
        for f in band(m, rings[a], rings[a + 1], ax, col): add(f, col)
    # flat tail: a thin ring round the rim (dark; green with the body while refuelling, so a receiver right behind
    # sees it, Kuoyi 2026-12-27) and the dark centre the hose comes out of
    last = rings[-1]
    ft = m.v[last[0] - m.slot][2]
    inner = list(dict.fromkeys(m.vert(x0 + px, u0 + pu, ft) for px, pu in octo(TAIL_IN)))
    ins = [inner[round(i * len(inner) / 8) % len(inner)] for i in range(8)] if len(inner) < 8 else inner
    for i in range(8):
        q = list(dict.fromkeys([last[i], last[(i + 1) % 8], ins[(i + 1) % 8], ins[i]]))
        if len(q) >= 3: add(m.face(q, (0, 0, -1), m.v[q[0] - m.slot], C_DARK), C_DARK)
    faces.extend(m.face(inner, (0, 0, -1), m.v[inner[0] - m.slot], C_DARK))
    buf = m.buf()
    assert POD_SLOT + len(m.v) <= PROP_SLOT
    return buf, faces, fl


def prop_part():
    """EA-18G ALQ-99 ram-air turbine (f18g_pods.prop): two 1 x 1 blades at the axis, both sides drawn, turned by the
    C4 roll (part coords: disc at the origin)."""
    m = Mesh(PROP_SLOT); faces = bytearray()
    for s_ in (1, -1):
        q = [m.vert(0, 0, 0), m.vert(s_, 0, 0), m.vert(s_, s_, 0), m.vert(0, s_, 0)]
        for n in ((0, 0, 1), (0, 0, -1)): faces += m.face(q, n, m.v[q[0] - m.slot], C_DARK)
    assert PROP_SLOT + len(m.v) <= HOSE_SLOT
    part = bytearray(struct.pack('<3h', 8, 8, 8)); p82 = len(part); part += m.buf() + faces + b'\x1E'
    return part, p82


def hose_part(cfg):
    """kc130_refuel.hose_part with the hose/drogue sizes above (part coords: pivot at origin, hose towards -fwd)."""
    TB = 20; slot = HOSE_SLOT
    m = Mesh(slot)
    SM, BG = octo(SMALL_R), octo(BIG_R)
    root = [m.vert(x, u, 0) for x, u in HOSE]
    mids = [[m.vert(x, u, -TB * k // SEG) for x, u in HOSE] for k in range(1, SEG)]
    tip = [m.vert(x, u, -TB) for x, u in HOSE]
    hub = [m.vert(x, u, -TB - HUB_D) for x, u in SM]
    rim = [m.vert(x, u, -TB - RIM_D) for x, u in BG]
    rim2 = [m.vert(x, u, -TB - BAND_D) for x, u in BG]
    ax = lambda f: (0, 0, f)
    tube = bytearray(); rings = [root] + mids + [tip]
    for a, b in zip(rings, rings[1:]):
        for i, f in enumerate(band(m, a, b, lambda f: (0, 0, f), C_HOSE)):
            f = bytearray(f)
            if i in (0, 2): f = f[:1] + struct.pack('<HH', F_NONRM, C_HOSE) + f[14:]   # bottom / top: no normal
            else: f[12:14] = struct.pack('<2b', 0, 0)                                 # side: plane point (x, 0, 0)
            tube += f
    dro = [('hub', m.face(hub[::-1], (0, 0, -1), m.v[hub[0] - slot], C_RIM))]
    dro += [('in', f) for f in band(m, hub, rim, ax, C_CONE_IN, inward=True)]
    dro += [('rim', f) for f in band(m, rim, rim2, ax, C_RIM)]
    dro += [('out', f) for f in band(m, hub, rim, ax, C_CONE_OUT)]
    dro.append(('hubf', m.face(hub, (0, 0, 1), m.v[hub[0] - slot], C_RIM)))
    part = bytearray(struct.pack('<3h', cfg.hdr, cfg.hdr, cfg.hdr)); p82 = len(part); part += m.buf()
    nd = len(part); part += bytes(14) + b'\x1E'
    o_dro = len(part); pts = []
    for kind, f in dro:
        w = widen(f, F_LITW)
        pts.append((len(part) + 15, struct.unpack_from('<h', w, 15)[0] + TB))
        part += w
    part += b'\x1E'
    o_tube = len(part); part += tube + b'\x1E'
    part[nd:nd + 14] = node(0x0C, 0, 0, 1, TB, o_dro - nd, o_tube - nd)
    mid = []
    for k, rr in enumerate(mids, 1):
        for v in rr: mid.append((p82 + m.voff(v) + 2, p82 + m.voff(v) + 4, k, m.v[v - slot][1]))
    verts = [(p82 + m.voff(k) + 2, m.v[k - slot][2] + TB) for k in tip + hub + rim + rim2]
    assert slot + len(m.v) <= 900
    return dict(b=part, p82=p82, verts=verts, mid=mid, pts=pts, nd_d=nd + 8, n=len(m.v))


def find_sh(c):
    """Locate root gosub, f18_stores SUB tank test, thunk dword."""
    tail = c.find(SIG); assert tail > 0
    o0, n, _, e = main_lod(c)[0]
    root = e
    while c[root] == 0xF6: root += 7
    while c[root] == 0x38:      # ww2auto / u2_core main LOD: `38 rel` over the F2 trailer copy to the model (MQ-25)
        root = root + 3 + struct.unpack_from('<h', c, root + 1)[0]
    F = {}
    if c[root:root + 3] == b'\xF0\x00\x68' and c[root + 7] == 0x68 and c[root + 12] == 0xC3:
        # flow root (a6_fold / a7_fold after the stores): `F0 push V1 push thunk ret` jumps to the fold block, which
        # draws the plane and ends with an F0 jump back to CONT = root + 18 (where the stores' root hook continued)
        mode = 'F'
        cont = root + 18
        backs = [m.start() for m in re.finditer(rb'\xF0\x00\x68(....)\x68....\xC3', bytes(c[:tail]), re.S)
                 if struct.unpack_from('<I', c, m.start() + 3)[0] == 0x1000 + cont]
        assert len(backs) == 1, ('need exactly one F0 jump back to the root continuation', [hex(x) for x in backs])
        F = dict(V1=struct.unpack_from('<I', c, root + 3)[0] - 0x1000, cont=cont, back=backs[0], thunk_root=root + 8)
        X = None
    else:
        mode = 'G'
        assert c[root:root + 2] == b'\x12\x00' and c[root + 4] == 0x38 and struct.unpack_from('<h', c, root + 5)[0] == 7 \
            and c[root + 7:root + 14] == b'\x1e' * 7, ('root is not the f18_stores gosub', hex(root), c[root:root + 14].hex())
        X = root + 4 + struct.unpack_from('<h', c, root + 2)[0]
    i = c.find(bytes.fromhex('803e0874'))
    if i < 0 and mode == 'F':   # no f18_stores SUB (ww2auto ROOT_FLOW build): pod always drawn (--always), no tank test
        return dict(tail=tail, root=root, X=X, tank_test=None, none_at=None, tank_at=None, thunk_dw=None, mode=mode, **F)
    assert i > 0 and c.find(bytes.fromhex('803e0874'), i + 1) < 0 and c[i - 4:i - 1] == bytes.fromhex('85f674')
    none_at = i + c[i - 1] if c[i - 1] < 128 else i + c[i - 1] - 256
    tank_at = i + 5 + c[i + 4]
    assert c[none_at:none_at + 2] == b'\x31\xc0' and c[tank_at] == 0xB8, (c[none_at:none_at + 4].hex(), c[tank_at:tank_at + 4].hex())
    m = re.search(rb'\x5f\x5e\x5a\x59\x50\x68(....)\xc3', bytes(c[i:i + 0x200]), re.S)
    thunk_dw = i + m.start() + 6
    return dict(tail=tail, root=root, X=X, tank_test=i, none_at=none_at, tank_at=tank_at, thunk_dw=thunk_dw, mode=mode, **F)


class NeedRoom(Exception): pass


def build(src, dst, st, at, preview=None, grow=0, demo=None, always=False, split=None):
    d = bytearray(open(src, 'rb').read())
    if grow:
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(d, grow))
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    shift = struct.unpack_from('<H', c, 6)[0]
    cfg = Cfg(st, at, shift, always, split)
    L = find_sh(c); tail = L['tail']
    assert L['tank_test'] is not None or always, 'no f18_stores SUB: only --always (pod built into the SH) works'
    print('shift', shift, 'U', cfg.U, {k: (hex(v) if isinstance(v, int) else v) for k, v in L.items()})

    blk = bytearray()
    rel = lambda frm, to: struct.pack('<h', to - frm)       # i16 relative to `frm` (end of the field), CODE offsets
    T = lambda o: tail + o                                   # block offset -> CODE offset
    FMODE = L['mode'] == 'F'
    o_on = o_off = o_ret = None
    if not FMODE:
        # ---- OFF: gosub plane, then far return to root+14
        o_off = len(blk); blk += b'\x12\x00' + rel(T(o_off) + 4, L['X'])
        o_ret = len(blk); blk += b'\xF0\x00' + b'\xEB\x05\x68' + struct.pack('<I', 0x1000 + L['root'] + 14)
        o_retx = len(blk); blk += bytes(32)          # x86 filled below
        # ---- ON: node on the pod top; A = plane then pod (eye below), B = pod then plane
        o_on = len(blk); blk += bytes(14) + b'\x38\x00\x00'
        a0 = len(blk); blk += b'\x12\x00\x00\x00' + b'\x12\x00\x00\x00' + b'\x1E'
        b0 = len(blk); blk += b'\x12\x00\x00\x00' + b'\x12\x00\x00\x00' + b'\x1E'
        struct.pack_into('<h', blk, o_on + 15, len(blk) - (o_on + 17))
        blk += b'\x38\x00\x00'; o_onj = len(blk) - 3          # -> OFF's far return
        blk[o_on:o_on + 14] = node(0x0C, -1, -cfg.top, 0, 0, a0 - o_on, b0 - o_on)   # -(up - top) >= 0: eye below the pod top
    else:
        # flow root: root F0 -> PRE -> main x86 -> JPLANE (far jump to the fold block = plane), or BEFORE (pod, then
        # JPLANE).  The fold block's jump back to CONT now goes to POST: pod after the plane (FLAG set), then CONT.
        o_pre = len(blk); blk += b'\xF0\x00\xE9' + bytes(4)
        o_jplane = len(blk); blk += b'\xF0\x00' + bytes(32)
        o_before = len(blk); blk += b'\x12\x00\x00\x00' + b'\x38' + struct.pack('<h', o_jplane - (o_before + 7))
        o_post = len(blk); blk += b'\xF0\x00' + bytes(48)
        o_pafter = len(blk); blk += b'\x12\x00\x00\x00'
        o_jcont = len(blk); blk += b'\xF0\x00' + bytes(32)
    # ---- pod group (gosub target): pod verts, node hose/pod on the tail plane
    o_grp = len(blk)
    pbuf, pfaces, pfl = pod_part(cfg)
    blk += pbuf
    sn = len(blk); blk += bytes(14) + b'\x38\x00\x00'
    c4 = len(blk); blk += b'\xC4\x00' + bytes(14) + b'\x1E'
    # B = pod body + RAT, split by the prop disc plane: eye ahead -> body then prop, else prop then body
    o_pf = len(blk); blk += bytes(14) + b'\x38\x00\x00'
    pa = len(blk); blk += b'\x12\x00\x00\x00' * 2 + b'\x1E'
    pb = len(blk); blk += b'\x12\x00\x00\x00' * 2 + b'\x1E'
    struct.pack_into('<h', blk, o_pf + 15, len(blk) - (o_pf + 17))
    blk += b'\x1E'
    struct.pack_into('<h', blk, sn + 15, len(blk) - (sn + 17))
    blk += b'\x00\x00'
    o_pfs = len(blk); blk += pfaces + b'\x00\x00'
    podf = [(o_pfs + o, col) for o, col in pfl]
    o_pc = len(blk); blk += b'\xC4\x00' + bytes(14) + b'\x00\x00'
    disc = cfg.axis[2] + POD_ST[0][0] + PROP_F
    blk[o_pf:o_pf + 14] = node(0x0C, 0, 0, 1, -disc, pa - o_pf, pb - o_pf)
    for base_, order in ((pa, (o_pfs, o_pc)), (pb, (o_pc, o_pfs))):
        for k, tg in enumerate(order): struct.pack_into('<h', blk, base_ + 4 * k + 2, tg - (base_ + 4 * k + 4))
    struct.pack_into('<3h', blk, o_pc + 2, cfg.axis[0], cfg.axis[1], disc)
    blk[sn:sn + 14] = node(0x0C, 0, 0, 1, -cfg.tail, c4 - sn, o_pf - sn)    # eye ahead of the tail: hose first
    if not FMODE:
        for base, order in ((a0, ('X', 'G')), (b0, ('G', 'X'))):
            for k, w in enumerate(order):
                fo = base + 4 * k
                tgt = L['X'] if w == 'X' else T(o_grp)
                struct.pack_into('<h', blk, fo + 2, tgt - (T(fo) + 4))
        struct.pack_into('<h', blk, o_onj + 1, o_ret - (o_onj + 3))
    else:
        for fo in (o_before, o_pafter): struct.pack_into('<h', blk, fo + 2, o_grp - (fo + 4))
    # ---- hose part
    while len(blk) % 2: blk += b'\x1E'
    H = hose_part(cfg); o_h = len(blk); blk += H['b']
    while len(blk) % 2: blk += b'\x1E'
    PP, pp82 = prop_part(); o_pp = len(blk); blk += PP
    struct.pack_into('<h', blk, o_pc + 14, o_pp + pp82 - (o_pc + 16))
    struct.pack_into('<3h', blk, c4 + 2, *cfg.piv)
    struct.pack_into('<h', blk, c4 + 14, o_h + H['p82'] - (c4 + 16))
    if not FMODE:
        assert -32768 <= L['X'] - T(len(blk)) and L['X'] - T(0) < 32768, 'plane chain out of i16 reach of the block'
    # ---- data
    while len(blk) % 4: blk += b'\0'
    D = {}
    def var(name, size, init=b''):
        D[name] = len(blk); blk.extend((init + b'\0' * size)[:size])
    fl = lambda v: struct.pack('<f', v)
    var('SLOTS', 8 * 64)
    for k in ('DT', 'TMP', 'DX', 'DY', 'DZ', 'COS', 'SIN', 'RIGHT', 'FWD', 'RS', 'BACK', 'DOWN', 'L', 'PITCH', 'YAW',
              'RI', 'FI', 'UI', 'CONT', 'TP', 'TH', 'TE', 'NOSE'):
        var(k, 4)
    U = cfg.U
    var('K256', 4, fl(1 / 256)); var('KANG', 4, fl(2 * math.pi / 65536)); var('KFA', 4, fl(65536 / (2 * math.pi)))
    var('PIVF', 4, fl(cfg.piv[2] * U)); var('PF', 4); var('PU', 4, fl(-cfg.piv[1] * U)); var('PX', 4, fl(cfg.piv[0] * U))
    var('FLAG', 4); var('ENTRY', 8); var('MSGTXT', len(MSG), MSG); var('MSGSTART', len(MSG_START), MSG_START)
    VT = H['verts'] + H['pts']
    var('VTAB', 4 * len(VT)); var('MTAB', 10 * len(H['mid'])); var('GTAB', 3 * len(podf))
    while len(blk) % 16: blk += b'\x90'
    o_main = len(blk)
    base0 = o_main + 3 + 1 + 1 + 5
    for k, (vo, off) in enumerate(VT): struct.pack_into('<hh', blk, D['VTAB'] + 4 * k, o_h + vo - base0, off)
    for k, (fo, uo, kk, u0) in enumerate(H['mid']):
        struct.pack_into('<5h', blk, D['MTAB'] + 10 * k, o_h + fo - base0, o_h + uo - base0, kk, sag_g(kk), u0)
    for k, (fo, col) in enumerate(podf): struct.pack_into('<hB', blk, D['GTAB'] + 3 * k, fo - base0, col)

    hp = H; ST = cfg.st

    DTE, DTP = (cfg.stow * 256, 0) if not demo else (demo[0] * 256, int(demo[1] * DEG))   # demo: hose out with no receiver (renders)

    def main_src(base):
        r = lambda name: D[name] - base
        s = lambda off: off - base
        stcheck = '' if cfg.always else f'''    mov ecx, dword ptr [esi + 0x114]
    lea ecx, [esi + ecx + {ST * 0x11}]
    mov ecx, dword ptr [ecx]
    test ecx, ecx
    jz off
    cmp byte ptr [ecx], 8
    jne off
    mov ecx, dword ptr [ecx + 1]
    test ecx, ecx
    jz off
    cmp dword ptr [ecx], {struct.unpack('<I', NAME4)[0]}
    jne off
'''
        spin = f'''    movzx ecx, word ptr [0x580bec]
    mov esi, dword ptr [ecx*4 + 0x553848]
    xor eax, eax
    mov edx, dword ptr [esi + 0x34]
    add edx, {SPIN_STOP - 1}
    cmp edx, {2 * SPIN_STOP - 2}
    jbe spput
    call dword ptr [0x593758]
    imul eax, eax, {SPIN_RATE}
spput:
    mov word ptr [ebx + {s(o_pc + 12)}], ax
'''
        if not FMODE:
            exits = f'''    lea eax, [ebx + {s(o_on)}]
    jmp done
off:
    lea eax, [ebx + {s(o_off)}]'''
        else:   # eye up (model units, word 0x51cdac) above the pod top: pod first, else pod after the plane
            if cfg.split:    # MQ-25 wing pod: tilted plane (eye x, eye up); KA-6D bytes unchanged without --split
                nx, nu, dd = cfg.split
                test = f'''    movsx eax, word ptr [0x51cdaa]
    imul eax, eax, {nx}
    movsx ecx, word ptr [0x51cdac]
    imul ecx, ecx, {nu}
    add eax, ecx
    cmp eax, {dd}'''
            else:
                test = f'''    movsx eax, word ptr [0x51cdac]
    cmp eax, {cfg.top}'''
            exits = test + f'''
    jg pbefore
    mov byte ptr [ebx + {r('FLAG')}], 1
    lea eax, [ebx + {s(o_jplane)}]
    jmp done
pbefore:
    mov byte ptr [ebx + {r('FLAG')}], 0
    lea eax, [ebx + {s(o_before)}]
    jmp done
off:
    mov byte ptr [ebx + {r('FLAG')}], 0
    lea eax, [ebx + {s(o_jplane)}]'''
        geo = f"""
    mov eax, dword ptr [ebp + 20]
    sar eax, 8
    mov word ptr [ebx + {s(o_h + hp['nd_d'])}], ax
    neg eax
    lea esi, [ebx + {r('VTAB')}]
    mov ecx, {len(VT)}
v1:
    movsx edx, word ptr [esi]
    movsx edi, word ptr [esi + 2]
    add edi, eax
    mov word ptr [ebx + edx], di
    add esi, 4
    loop v1
    neg eax
    lea esi, [ebx + {r('MTAB')}]
    mov ecx, {len(hp['mid'])}
m1:
    movsx edx, word ptr [esi + 4]
    imul edx, eax
    sar edx, {SEG.bit_length() - 1}
    neg edx
    movsx edi, word ptr [esi]
    mov word ptr [ebx + edi], dx
    movsx edx, word ptr [esi + 6]
    imul edx, eax
    sar edx, 8
    neg edx
    movsx edi, word ptr [esi + 8]
    add edx, edi
    movsx edi, word ptr [esi + 2]
    mov word ptr [ebx + edi], dx
    add esi, 10
    loop m1
"""
        green = f"""
    lea esi, [ebx + {r('GTAB')}]
    mov ecx, {len(podf)}
    cmp dword ptr [ebx + {r('CONT')}], 0
    je gn
g1:
    movsx eax, word ptr [esi]
    mov word ptr [ebx + eax + 1], {F_GLOW}
    mov byte ptr [ebx + eax + 3], {C_GREEN}
    add esi, 3
    loop g1
    jmp gd
gn:
    movsx eax, word ptr [esi]
    mov dl, byte ptr [esi + 2]
    mov word ptr [ebx + eax + 1], {F_LIT}
    mov byte ptr [ebx + eax + 3], dl
    add esi, 3
    loop gn
gd:
"""
        return f"""
    sub esp, 8
    pushfd
    pushad
    call base
base:
    pop ebx
    xor eax, eax
    mov dword ptr [ebx + {r('CONT')}], eax
    mov dword ptr [ebx + {r('TP')}], {DTP}
    mov dword ptr [ebx + {r('TH')}], eax
    mov dword ptr [ebx + {r('TE')}], {DTE}
    movzx eax, word ptr [0x580bec]
    test eax, eax
    jz off
    cmp ax, word ptr [0x553838]
    jae off
    mov esi, dword ptr [eax*4 + 0x553848]
    test esi, esi
    jz off
    cmp byte ptr [esi], 4
    jne off
{stcheck}
    mov ecx, eax
    and ecx, 7
    shl ecx, 6
    lea ebp, [ebx + ecx + {r('SLOTS')}]
    inc eax
    mov edx, dword ptr [0x552928]
    cmp word ptr [ebp], ax
    je haveslot
    mov word ptr [ebp], ax
    mov dword ptr [ebp + 4], edx
    mov dword ptr [ebp + 8], 0
    mov dword ptr [ebp + 12], 0x70000000
    mov dword ptr [ebp + 16], {DTP}
    mov dword ptr [ebp + 20], {DTE}
haveslot:
    mov eax, edx
    sub edx, dword ptr [ebp + 4]
    mov dword ptr [ebp + 4], eax
    cmp edx, 256
    jbe dtok
    mov dword ptr [ebp + 16], {DTP}
    mov dword ptr [ebp + 20], {DTE}
    xor edx, edx
dtok:
    mov dword ptr [ebx + {r('DT')}], edx

    mov eax, dword ptr [esi + 0x15]
    sub eax, dword ptr [esi + 0x2f]
    cmp eax, {GROUND_AGL_FT * 256}
    jl animate
    movzx eax, word ptr [0x520a1c]
    test eax, eax
    jz animate
    cmp ax, word ptr [0x553838]
    jae animate
    mov edi, dword ptr [eax*4 + 0x553848]
    test edi, edi
    jz animate
    cmp edi, esi
    je animate
    cmp byte ptr [edi], 4
    jne animate
    test byte ptr [edi + 1], 1
    jz animate
    cmp word ptr [edi + 0xe], 0
    je animate
    mov al, byte ptr [edi + 9]
    xor al, byte ptr [esi + 9]
    test al, 0x80
    jnz animate

    fild dword ptr [edi + 0x11]
    fild dword ptr [esi + 0x11]
    fsubp st(1), st(0)
    fmul dword ptr [ebx + {r('K256')}]
    fstp dword ptr [ebx + {r('DX')}]
    fild dword ptr [edi + 0x15]
    fild dword ptr [esi + 0x15]
    fsubp st(1), st(0)
    fmul dword ptr [ebx + {r('K256')}]
    fstp dword ptr [ebx + {r('DY')}]
    fild dword ptr [edi + 0x19]
    fild dword ptr [esi + 0x19]
    fsubp st(1), st(0)
    fmul dword ptr [ebx + {r('K256')}]
    fstp dword ptr [ebx + {r('DZ')}]
    movzx eax, word ptr [esi + 0x1d]
    mov dword ptr [ebx + {r('TMP')}], eax
    fild dword ptr [ebx + {r('TMP')}]
    fmul dword ptr [ebx + {r('KANG')}]
    fsincos
    fstp dword ptr [ebx + {r('COS')}]
    fstp dword ptr [ebx + {r('SIN')}]
    fld dword ptr [ebx + {r('DX')}]
    fmul dword ptr [ebx + {r('COS')}]
    fld dword ptr [ebx + {r('DZ')}]
    fmul dword ptr [ebx + {r('SIN')}]
    fsubp st(1), st(0)
    fst dword ptr [ebx + {r('RIGHT')}]
    fistp dword ptr [ebx + {r('RI')}]
    fld dword ptr [ebx + {r('DX')}]
    fmul dword ptr [ebx + {r('SIN')}]
    fld dword ptr [ebx + {r('DZ')}]
    fmul dword ptr [ebx + {r('COS')}]
    faddp st(1), st(0)
    fst dword ptr [ebx + {r('FWD')}]
    fistp dword ptr [ebx + {r('FI')}]
    fld dword ptr [ebx + {r('DY')}]
    fistp dword ptr [ebx + {r('UI')}]

    mov eax, dword ptr [ebx + {r('FI')}]
    cmp eax, 0
    jg animate
    cmp eax, {-APP_BACK}
    jl animate
    mov eax, dword ptr [ebx + {r('RI')}]
    cmp eax, {-APP_SIDE}
    jl animate
    cmp eax, {APP_SIDE}
    jg animate
    mov eax, dword ptr [ebx + {r('UI')}]
    cmp eax, {-APP_DOWN}
    jl animate
    cmp eax, {APP_UP}
    jg animate
    mov dword ptr [ebx + {r('TP')}], {int(TRAIL_P * DEG)}
    mov dword ptr [ebx + {r('TE')}], {cfg.trail * 256}

    mov ecx, {int(PROBE_FWD)}
    mov eax, dword ptr [edi + 5]
    test eax, eax
    jz nosedef
    mov eax, dword ptr [eax + 0xf]
    test eax, eax
    jz nosedef
    cmp word ptr [eax + 0xe], 0xf2
    jne nosedef
    movzx edx, word ptr [eax + 0x10]
    movsx edx, word ptr [eax + edx + 0x12 + 14]
    cmp edx, 10
    jl nosedef
    cmp edx, 400
    jg nosedef
    mov ecx, edx
nosedef:
    mov dword ptr [ebx + {r('NOSE')}], ecx
    fild dword ptr [ebx + {r('NOSE')}]
    fsub dword ptr [ebx + {r('PIVF')}]
    fstp dword ptr [ebx + {r('PF')}]
    fld dword ptr [ebx + {r('RIGHT')}]
    fsub dword ptr [ebx + {r('PX')}]
    fstp dword ptr [ebx + {r('RS')}]
    fld dword ptr [ebx + {r('FWD')}]
    fadd dword ptr [ebx + {r('PF')}]
    fchs
    fstp dword ptr [ebx + {r('BACK')}]
    fld dword ptr [ebx + {r('DY')}]
    fadd dword ptr [ebx + {r('PU')}]
    fchs
    fstp dword ptr [ebx + {r('DOWN')}]
    fld dword ptr [ebx + {r('DOWN')}]
    fld dword ptr [ebx + {r('BACK')}]
    fpatan
    fmul dword ptr [ebx + {r('KFA')}]
    fistp dword ptr [ebx + {r('PITCH')}]
    fld dword ptr [ebx + {r('RS')}]
    fld dword ptr [ebx + {r('BACK')}]
    fpatan
    fmul dword ptr [ebx + {r('KFA')}]
    fistp dword ptr [ebx + {r('YAW')}]
    fld dword ptr [ebx + {r('RS')}]
    fmul st(0), st(0)
    fld dword ptr [ebx + {r('DOWN')}]
    fmul st(0), st(0)
    faddp st(1), st(0)
    fld dword ptr [ebx + {r('BACK')}]
    fmul st(0), st(0)
    faddp st(1), st(0)
    fsqrt
    fistp dword ptr [ebx + {r('L')}]
    fld dword ptr [ebx + {r('BACK')}]
    fistp dword ptr [ebx + {r('BACK')}]

    mov eax, dword ptr [ebx + {r('L')}]
    cmp eax, {NEAR_L}
    jg animate
    cmp dword ptr [ebx + {r('BACK')}], 0
    jle animate
    mov eax, dword ptr [ebx + {r('PITCH')}]
    cmp eax, {int(P_MIN * DEG)}
    jge p1
    mov eax, {int(P_MIN * DEG)}
p1:
    cmp eax, {int(P_MAX * DEG)}
    jle p2
    mov eax, {int(P_MAX * DEG)}
p2:
    mov dword ptr [ebx + {r('TP')}], eax
    mov eax, dword ptr [ebx + {r('YAW')}]
    neg eax
    cmp eax, {int(-YAW_LIM * DEG)}
    jge y1
    mov eax, {int(-YAW_LIM * DEG)}
y1:
    cmp eax, {int(YAW_LIM * DEG)}
    jle y2
    mov eax, {int(YAW_LIM * DEG)}
y2:
    mov dword ptr [ebx + {r('TH')}], eax
    mov eax, dword ptr [ebx + {r('L')}]
    sub eax, {int(2 * HUB_D * U)}
    imul eax, eax, {cfg.ft2u256}
    cmp eax, 256
    jge e1
    mov eax, 256
e1:
    cmp eax, {cfg.hmax * 256}
    jle e2
    mov eax, {cfg.hmax * 256}
e2:
    mov dword ptr [ebx + {r('TE')}], eax

    mov eax, dword ptr [ebx + {r('L')}]
    cmp eax, {L_MIN}
    jl animate
    cmp eax, {L_MAX}
    jg animate
    mov eax, dword ptr [ebx + {r('PITCH')}]
    cmp eax, {int(P_MIN * DEG)}
    jl animate
    cmp eax, {int(P_MAX * DEG)}
    jg animate
    mov eax, dword ptr [ebx + {r('YAW')}]
    cmp eax, {int(-YAW_LIM * DEG)}
    jl animate
    cmp eax, {int(YAW_LIM * DEG)}
    jg animate
    mov ax, word ptr [edi + 0x1d]
    sub ax, word ptr [esi + 0x1d]
    cwde
    cmp eax, {int(-HDG_LIM * DEG)}
    jl animate
    cmp eax, {int(HDG_LIM * DEG)}
    jg animate
    mov eax, dword ptr [edi + 0x34]
    sub eax, dword ptr [esi + 0x34]
    cmp eax, {-SPD_LIM * 256}
    jl animate
    cmp eax, {SPD_LIM * 256}
    jg animate
    mov dword ptr [ebx + {r('CONT')}], 1

    mov eax, dword ptr [edi + 5]
    mov ecx, dword ptr [eax + 0x165]
    shl ecx, 8
    mov eax, dword ptr [edi + 0x1fc]
    cmp eax, ecx
    jge animate
    cmp word ptr [ebp + 14], 256
    jb nostart
    push eax
    push ecx
    lea eax, [ebx + {r('MSGSTART')}]
    call sendmsg
    pop ecx
    pop eax
nostart:
    mov word ptr [ebp + 14], 0
    mov edx, dword ptr [ebx + {r('DT')}]
    imul edx, edx, {RATE}
    add eax, edx
    cmp eax, ecx
    jl notfull
    mov dword ptr [edi + 0x1fc], ecx
    lea eax, [ebx + {r('MSGTXT')}]
    call sendmsg
    jmp animate
notfull:
    mov dword ptr [edi + 0x1fc], eax

animate:
    cmp dword ptr [ebx + {r('CONT')}], 0
    jne inbox
    movzx eax, word ptr [ebp + 14]
    add eax, dword ptr [ebx + {r('DT')}]
    cmp eax, 30000
    jbe ob1
    mov eax, 30000
ob1:
    mov word ptr [ebp + 14], ax
inbox:
    mov edx, dword ptr [ebx + {r('DT')}]
    imul edx, edx, {STEP}
    movsx eax, word ptr [ebp + 16]
    mov ecx, dword ptr [ebx + {r('TP')}]
    call approach
    mov word ptr [ebp + 16], ax
    mov word ptr [ebx + {s(c4 + 10)}], ax
    movsx eax, word ptr [ebp + 18]
    mov ecx, dword ptr [ebx + {r('TH')}]
    call approach
    mov word ptr [ebp + 18], ax
    mov word ptr [ebx + {s(c4 + 8)}], ax
    mov edx, dword ptr [ebx + {r('DT')}]
    imul edx, edx, {cfg.rate_u}
    mov eax, dword ptr [ebp + 20]
    mov ecx, dword ptr [ebx + {r('TE')}]
    call approach
    mov dword ptr [ebp + 20], eax
{geo}
{green}
{spin}
{exits}
done:
    mov dword ptr [esp + 40], eax
    mov eax, dword ptr [ebx + THUNKREL]
    mov dword ptr [esp + 36], eax
    popad
    popfd
    ret

sendmsg:
    push eax
    mov eax, 0x48d410
    call eax
    pop eax
    lea ecx, [ebx + {r('ENTRY')}]
    mov dword ptr [ecx], eax
    mov dword ptr [ecx + 4], 0
    mov eax, 0x48d420
    call eax
    movzx ecx, word ptr [0x580bec]
    movzx edx, word ptr [0x520a1c]
    mov eax, 0x48e950
    call eax
    ret

approach:
    mov edi, ecx
    sub edi, eax
    cmp edi, edx
    jle a1
    mov edi, edx
a1:
    neg edx
    cmp edi, edx
    jge a2
    mov edi, edx
a2:
    neg edx
    add eax, edi
    ret
"""

    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    base = o_main + 3 + 1 + 1 + 5
    THK = L['thunk_root'] if FMODE else L['thunk_dw']
    src = main_src(base).replace('THUNKREL', str(THK - T(base)))
    main_code = bytes(ks.asm(src, 0)[0])
    assert main_code[:6] == b'\x83\xec\x08\x9c\x60\xe8'
    blk += main_code
    # ---- buddy check (jumped to from the SUB's tank test) : esi = weapon type
    o_chk = len(blk)
    def at_code(src_lines, here):
        return bytes(ks.asm(src_lines, here)[0])
    chk = "" if L['tank_test'] is None else f"""
    cmp byte ptr [esi], 8
    jne {L['tank_test'] + 5}
    mov eax, dword ptr [esi + 1]
    test eax, eax
    jz tank
    cmp dword ptr [eax], {struct.unpack('<I', NAME4)[0]}
    jne tank
    jmp {L['none_at']}
tank:
    jmp {L['tank_at']}
"""
    if L['tank_test'] is not None: blk += at_code(chk, T(o_chk))
    def farjmp(here, target):
        """x86 placed at CODE offset `here` that resumes the bytecode at CODE offset `target` (no i16 limit)"""
        return at_code(f"""
    call b2
b2:
    pop eax
    lea ebx, [eax + {target - (here + 5)}]
    push ebx
    push dword ptr [eax + {THK - (here + 5)}]
    ret
""", 0)
    if not FMODE:
        rb = farjmp(T(o_retx), L['root'] + 14); assert len(rb) <= 32
        blk[o_retx:o_retx + len(rb)] = rb
    else:
        struct.pack_into('<i', blk, o_pre + 3, o_main - (o_pre + 7))
        for at_, tg in ((o_jplane, L['V1']), (o_jcont, L['cont'])):
            rb = farjmp(T(at_ + 2), tg); assert len(rb) <= 32
            blk[at_ + 2:at_ + 2 + len(rb)] = rb
        here = T(o_post + 2)
        pb = at_code(f"""
    call b2
b2:
    pop eax
    cmp byte ptr [eax + {T(D['FLAG']) - (here + 5)}], 0
    je j1
    lea ebx, [eax + {T(o_pafter) - (here + 5)}]
    jmp j2
j1:
    lea ebx, [eax + {L['cont'] - (here + 5)}]
j2:
    push ebx
    push dword ptr [eax + {THK - (here + 5)}]
    ret
""", 0)
        assert len(pb) <= 48; blk[o_post + 2:o_post + 2 + len(pb)] = pb
    while len(blk) % 2: blk += b'\x90'

    # ---- patches in the original CODE
    rp = L['root']
    if not FMODE:
        # root: F0 00 | EB 05 | 68 imm32 (web viewers: resume at OFF) | E9 rel32 -> main x86
        rootb = b'\xF0\x00\xEB\x05\x68' + struct.pack('<I', 0x1000 + T(o_off)) + b'\xE9' + struct.pack('<i', T(o_main) - (rp + 14))
        assert len(rootb) == 14
        c[rp:rp + 14] = rootb
    tt = L['tank_test']
    if not cfg.always: c[tt:tt + 5] = b'\xE9' + struct.pack('<i', T(o_chk) - (tt + 5))
    R0 = struct.unpack_from('<h', c, 4)[0]
    struct.pack_into('<h', c, 4, max(R0, cfg.bound))
    check_relocs(d, pe, code, c)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if code['va'] + len(c) + len(blk) > nxt:
        print('block', len(blk), 'o_main', o_main, 'main', len(main_code), 'room', nxt - code['va'] - len(c))
        raise NeedRoom(code['va'] + len(c) + len(blk) - nxt)
    out = bytearray(insert_blocks(d, pe, secs, code, c, tail, bytes(blk)))
    assert len(out) < 65536, len(out)
    pe3, o3, s3 = pe_sections(out)
    if FMODE:   # reloc'd dwords: root F0 -> PRE, fold block's back jump -> POST (values set after the insert)
        cb = next(x for x in s3 if x['name'] == 'CODE')['ro']
        assert struct.unpack_from('<I', out, cb + rp + 3)[0] == 0x1000 + L['V1']
        struct.pack_into('<I', out, cb + rp + 3, 0x1000 + T(o_pre))
        assert struct.unpack_from('<I', out, cb + L['back'] + 3)[0] == 0x1000 + L['cont']
        struct.pack_into('<I', out, cb + L['back'] + 3, 0x1000 + T(o_post))
    so = sorted(s3, key=lambda x: x['va'])
    for a_, b_ in zip(so, so[1:]): assert a_['va'] + a_['vs'] <= b_['va'], f"{a_['name']} VA overlaps {b_['name']}"
    open(dst, 'wb').write(out)
    info = dict(o_pc=o_pc, tail=tail, blk=len(blk), size=len(out), o_main=o_main, o_on=o_on, o_off=o_off, o_grp=o_grp, c4=c4,
                o_h=o_h, o_chk=o_chk, o_ret=o_ret, F=(dict(pre=o_pre, jplane=o_jplane, before=o_before, post=o_post, pafter=o_pafter, jcont=o_jcont) if FMODE else None), R=(R0, max(R0, cfg.bound)), cfg=cfg, L=L, H=H, D=D, podf=podf)
    if preview and not FMODE:
        # web viewers / renderers: root resumes at ON instead of OFF, hose trailed
        d2 = bytearray(out); cd3 = next(x for x in s3 if x['name'] == 'CODE'); b = cd3['ro']
        struct.pack_into('<I', d2, b + rp + 5, 0x1000 + T(o_on))
        Ln = cfg.trail
        set_hose(d2, b + tail, info, Ln, TRAIL_P, 0)
        open(preview, 'wb').write(d2)
    return info


def set_hose(buf, b, info, Ln, pitch, yaw):
    H, c4 = info['H'], info['c4']; o = info['o_h']
    struct.pack_into('<h', buf, b + o + H['nd_d'], Ln)
    for vo, off in H['verts']: struct.pack_into('<h', buf, b + o + vo, -Ln + off)
    for po, off in H['pts']: struct.pack_into('<h', buf, b + o + po, -Ln + off)
    for fo, uo, k, u0 in H['mid']:
        struct.pack_into('<h', buf, b + o + fo, -(Ln * k >> 3))
        struct.pack_into('<h', buf, b + o + uo, u0 - (Ln * sag_g(k) >> 8))
    struct.pack_into('<h', buf, b + c4 + 10, int(pitch * DEG))
    struct.pack_into('<h', buf, b + c4 + 8, int(yaw * DEG))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--st', type=int, required=True)
    ap.add_argument('--at', required=True)
    ap.add_argument('--preview')
    ap.add_argument('--always', action='store_true', help='pod built into the SH: always drawn, no BUDDY.GAS needed')
    ap.add_argument('--split', help='flow root: nx,nu,d = pod drawn BEFORE the plane when eye x*nx + eye up*nu > d '
                    '(model units; default 0,1,pod top).  Wing pods: tilt it so the far side of the fuselage hides the pod')
    a = ap.parse_args()
    sp = tuple(int(v) for v in a.split.split(',')) if a.split else None
    at = tuple(int(v) for v in a.at.split(','))
    try: i = build(a.src, a.dst, a.st, at, a.preview, always=a.always, split=sp)
    except NeedRoom as e:
        g = (e.args[0] + 0xFFF) // 0x1000 * 0x1000; print('grow_vas', hex(g))
        i = build(a.src, a.dst, a.st, at, a.preview, grow=g, always=a.always, split=sp)
    print({k: (hex(v) if isinstance(v, int) else v) for k, v in i.items() if k in ('tail', 'blk', 'size', 'o_main', 'R')})
