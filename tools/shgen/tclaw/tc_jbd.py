"""Tiger's Claw jet blast deflector (JBD), the CVN68 way (Kuoyi-approved NIMZ_26..28 behaviour), inside the ship SH:
  * a 1 vu plate behind the catapult start, deck texture toward the plane, red/white striped edges, dark pit under it;
  * poses 12/25/40/55 deg; rises 1 pose per 64 ticks while a slow aircraft (|speed| < 40 ft/s) stands within
    +-10 vu x / +-12 vu f of the catapult start (in SHIP-local coords, so it works while the carrier flies, pitches, rolls),
    stays up 3 s after the plane leaves, then lowers 1 pose per 128 ticks (CVN68 JLOG, one catapult);
  * drawn after the high-LOD ship and the wires (ship_wires.build(extra=...)).
State per drawn carrier object (idx & 3)."""
import math, struct, sys, os
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.join(_HERE, '..', 'invincible'), os.path.join(_HERE, '..', 'ship_wires'), os.path.join(_HERE, '..')]
import numpy as np
import essex_build as E
import tc_geom as G
import tc_pic
from ship_wires import x86, eye_cull

JBD_HINGE, JBD_LEN, JBD_W, JBD_T = 26, 11, 16, 1
POSES = (('A', 12), ('H', 25), ('M', 40), ('U', 55))
ZONE_F, ZONE_X, SLOW = 12 * 4, 10 * 4, 0x2800
HOLD, RISE_SH, DOWN_SH = 3 * 256, 6, 7


def parts(ang):
    x0, f0 = G.CAT
    d = np.array([0.0, 1.0, 0.0]); n = np.array([1.0, 0, 0]); z = np.array([0, 0, 1.0])
    h = np.array([x0, f0, G.ZD]) - d * JBD_HINGE
    a_ = math.radians(ang)
    up = -d * math.cos(a_) + z * math.sin(a_)
    fn = d * math.sin(a_) + z * math.cos(a_)
    w = JBD_W / 2
    rnd = lambda p: np.round(p)
    H1, H2 = rnd(h - n * w), rnd(h + n * w)
    T1, T2 = rnd(H1 + up * JBD_LEN), rnd(H2 + up * JBD_LEN)
    off = np.round(fn * JBD_T)
    if not off.any(): off = np.array([0.0, 0, 1.0])
    U1, U2, B1, B2 = T1 - off, T2 - off, H1 - off, H2 - off
    F1, F2 = H1 - d * JBD_LEN, H2 - d * JBD_LEN
    E.reset()
    P = lambda *q: [tuple(p) for p in q]
    E.poly(P(H1, H2, F2, F1), (0, 0, 1), col=0x9e)                                     # pit
    u0, u1, v0, v1 = tc_pic.TILES['DECK']
    m = {tuple(int(c) for c in H1): (u0 + 40, v0 + 40), tuple(int(c) for c in H2): (u0 + 88, v0 + 40),
         tuple(int(c) for c in T2): (u0 + 88, v0 + 8), tuple(int(c) for c in T1): (u0 + 40, v0 + 8)}
    E.poly(P(H1, H2, T2, T1), tuple(fn), uv=lambda q, m=m: m[tuple(int(round(c)) for c in q)], tcol=G.C_DECK)
    E.poly(P(B1, U1, U2, B2), tuple(-fn), col=0x99)
    s0, s1, t0, t1 = tc_pic.TILES['JBDS']
    for q, o, L in ((P(T1, T2, U2, U1), up, JBD_W), (P(H1, T1, U1, B1), -n, JBD_LEN), (P(H2, T2, U2, B2), n, JBD_LEN)):
        corners = {tuple(int(round(c)) for c in q[0]): (s0, t0), tuple(int(round(c)) for c in q[1]): (s0 + (s1 - s0) * min(1, L / JBD_W), t0),
                   tuple(int(round(c)) for c in q[2]): (s0 + (s1 - s0) * min(1, L / JBD_W), t1), tuple(int(round(c)) for c in q[3]): (s0, t1)}
        E.poly(q, tuple(o), uv=lambda p, m=corners: m.get(tuple(int(round(c)) for c in p), (s0, t0)), tcol=0xa1)
    return list(E.V), list(E.FACES)


def frame_parts():
    """v2 (Kuoyi 2026-12-22): red/white frame painted on the deck round the JBD pit (drawn after the deck)"""
    x0, f0 = G.CAT
    h = f0 - JBD_HINGE
    xa, xb, fa, fb = x0 - JBD_W / 2 - 2, x0 + JBD_W / 2 + 2, h - JBD_LEN - 2, h + 2     # outer edge
    z = G.ZD
    s0, s1, t0, t1 = tc_pic.TILES['JBDS']
    E.reset()
    def strip(P, L):
        uu = s0 + (s1 - s0) * min(1.0, L / 16.0)
        m = {tuple(int(round(c)) for c in P[0]): (s0, t0), tuple(int(round(c)) for c in P[1]): (uu, t0),
             tuple(int(round(c)) for c in P[2]): (uu, t1), tuple(int(round(c)) for c in P[3]): (s0, t1)}
        E.poly(P, (0, 0, 1), uv=lambda q, m=m: m[tuple(int(round(c)) for c in q)], tcol=0xa1)
    strip([(xa, fa, z), (xb, fa, z), (xb, fa + 2, z), (xa, fa + 2, z)], xb - xa)
    strip([(xa, fb - 2, z), (xb, fb - 2, z), (xb, fb, z), (xa, fb, z)], xb - xa)
    strip([(xa, fa + 2, z), (xa + 2, fa + 2, z), (xa + 2, fb - 2, z), (xa, fb - 2, z)], fb - fa)
    strip([(xb - 2, fa + 2, z), (xb, fa + 2, z), (xb, fb - 2, z), (xb - 2, fb - 2, z)], fb - fa)
    return list(E.V), list(E.FACES)


def frame(a):
    V, F = frame_parts()
    a.emit(struct.pack('<BBHH', 0x82, 0, len(V), 0))
    for v in V: a.emit(struct.pack('<hhh', *[int(c) for c in v]))
    for f in F: E.emit_face(a, f)
    a.ret()


def variant(a, ang):
    V, F = parts(ang)
    a.emit(struct.pack('<BBHH', 0x82, 0, len(V), 0))
    for v in V: a.emit(struct.pack('<hhh', *[int(c) for c in v]))
    for f in F: E.emit_face(a, f)
    a.ret()


def extra(a, th):
    """entry XTRA: F0 -> JLOG picks the pose (or nothing) -> continue there"""
    force = os.environ.get('JBD_FORCE')            # preview only: A|H|M|U = always draw that pose (no x86)
    if force:
        a.emit(b'\x48\x00'); a.rel16('J' + force)
    else:
        a.emit(b'\xF0\x00')
    x86(a, eye_cull(int(G.DECK_HW), int(G.ZD), int(G.RAIL_Z), 'NONE', "mov eax, {LOG}\ncall eax")
        + "push eax\npush {THUNK}\nret", dict(LOG=('JLOG', 0), THUNK=(th, 0), NONE=('JHID', 0)))
    a.label('JHID'); a.ret()
    a.label('JNONE'); a.call('JFRAME'); a.ret()
    for nm, ang in POSES:
        a.label('J' + nm); a.call('JFRAME'); variant(a, ang)
    a.label('JFRAME'); frame(a)
    lx, lf = int(G.CAT[0] * 4), int(G.CAT[1] * 4)
    a.label('JPAR'); a.emit(struct.pack('<4i', lx - ZONE_X, lx + ZONE_X, lf - ZONE_F, lf + ZONE_F))
    for nm, _ in POSES: a.abs32('J' + nm)
    a.label('JST'); a.emit(bytes(4 * 8))
    a.label('JLOG')
    x86(a, f"""
        pushad
        sub esp, 0x40
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz none
        and ecx, 3
        lea edi, [ecx*8 + {{JST}}]
        movzx eax, word ptr [esi + 0x21]
        push eax
        movzx eax, word ptr [esi + 0x1f]
        push eax
        movzx eax, word ptr [esi + 0x1d]
        push eax
        lea eax, [esp + 12]
        push eax
        mov eax, 0x4d5e58
        call eax
        mov dword ptr [esp + 0x34], 0
        xor ebx, ebx
    scan:
        movzx eax, word ptr [0x553838]
        cmp ebx, eax
        jae scanned
        mov eax, dword ptr [ebx*4 + 0x553848]
        test eax, eax
        jz next
        cmp eax, esi
        je next
        cmp byte ptr [eax], 4
        jne next
        test byte ptr [eax + 1], 1
        jz next
        mov ecx, dword ptr [eax + 0x34]
        add ecx, {SLOW}
        cmp ecx, {2 * SLOW}
        ja next
        mov ecx, dword ptr [eax + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [eax + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [eax + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
        cmp ecx, 3000
        jg next
        cmp ecx, -3000
        jl next
        mov dword ptr [esp + 0x28], ecx
        movsx eax, word ptr [esp + 0]
        imul eax, dword ptr [esp + 0x20]
        mov ecx, eax
        movsx eax, word ptr [esp + 2]
        imul eax, dword ptr [esp + 0x24]
        add ecx, eax
        movsx eax, word ptr [esp + 4]
        imul eax, dword ptr [esp + 0x28]
        add ecx, eax
        sar ecx, 15
        movsx eax, word ptr [esp + 6]
        imul eax, dword ptr [esp + 0x20]
        mov edx, eax
        movsx eax, word ptr [esp + 8]
        imul eax, dword ptr [esp + 0x24]
        add edx, eax
        movsx eax, word ptr [esp + 10]
        imul eax, dword ptr [esp + 0x28]
        add edx, eax
        sar edx, 15
        add edx, 40
        cmp edx, 480
        ja next
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 15
        mov eax, {{PAR}}
        cmp ecx, dword ptr [eax]
        jl next
        cmp ecx, dword ptr [eax + 4]
        jg next
        cmp ebp, dword ptr [eax + 8]
        jl next
        cmp ebp, dword ptr [eax + 12]
        jg next
        mov dword ptr [esp + 0x34], 1
    next:
        inc ebx
        jmp scan
    scanned:
        mov eax, dword ptr [0x552928]
        mov ebx, {{PAR}}
        cmp dword ptr [esp + 0x34], 0
        je absent
        cmp dword ptr [edi], 0
        jne have_first
        mov dword ptr [edi], eax
    have_first:
        mov dword ptr [edi + 4], eax
        mov ecx, eax
        sub ecx, dword ptr [edi]
        js reset
        shr ecx, {RISE_SH}
        inc ecx
        cmp ecx, 4
        jbe lvl
        jmp up4
    absent:
        mov dword ptr [edi], 0
        mov ecx, dword ptr [edi + 4]
        test ecx, ecx
        jz none
        neg ecx
        add ecx, eax
        js reset
        cmp ecx, {HOLD}
        jb up4
        sub ecx, {HOLD}
        shr ecx, {DOWN_SH}
        neg ecx
        add ecx, 3
        cmp ecx, 0
        jle reset
        jmp lvl
    up4:
        mov ecx, 4
    lvl:
        mov eax, dword ptr [ebx + ecx*4 + 12]
        jmp out
    reset:
        mov dword ptr [edi], 0
        mov dword ptr [edi + 4], 0
    none:
        mov eax, {{NONE}}
    out:
        mov dword ptr [esp + 0x40 + 28], eax
        add esp, 0x40
        popad
        ret
    """, dict(PAR=('JPAR', 0), JST=('JST', 0), NONE=('JNONE', 0)))
