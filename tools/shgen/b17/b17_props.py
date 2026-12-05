"""Real propeller blades for the 4-engine B-17 (A47 based) without C4 parts.

Same state logic as tools/shgen/rotor_stop.py (spooled thrust obj+0x1EE, HP, AGL, game clock 0x552928,
per-object table, spin up 8 s / down 15 s), but A47 crashed with new C4 parts, so the blades are baked:
8 frames over 120 deg (3 blades, 15 deg steps), each frame a plain block (82 buffer + faces).  The update
x86 picks the frame for each propeller (with a phase offset per engine) and writes its VA into CUR[p];
the F0 stub on each propeller pushes [CUR[p]] (blades, below the show speed) or the stock blur-disc group.
Stopped frame 0 has one blade straight down.
"""
import math, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from f14_nose import face_bytes as fbytes

NFR = 8                    # frames over 120 deg
TAGS = ['OL', 'IL', 'IR', 'OR']
PHASE = {'OL': 0, 'IL': 3, 'IR': 5, 'OR': 2}
FULL_REV = 10.0            # full propeller speed (rev/s), only matters for the spin-up/down time
SHOW_REV = 2.5             # blades shown below this
SPIN_UP_S, SPIN_DOWN_S = 8.0, 15.0
P_MIN = 3
REST_AGL = 32              # A47 trailer bbox up-min (gear down)
R0, RM, R1 = 3, 17, 20     # blade root, start of the yellow tip, tip
CH0, CHM, CH1 = 3.5, 3.0, 2.2
BLACK, YELLOW = 0xA0, 0xBC
U = lambda rev: round(rev * 65536 / 256 * 256)


def asm(src):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    enc, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm(src, 0)
    return bytes(enc)


def blade_frame(hub, th0, k=1):
    """vertices (x, fwd, up) and faces (col, local idx) for 3 blades at angle th0 (deg, 0 = up, + = toward +x)"""
    hx, hu, hf = hub
    V, F = [], []
    for b in range(3):
        t = math.radians(th0 + 120 * b)
        dx, du = math.sin(t), math.cos(t); px, pu = math.cos(t), -math.sin(t)
        ids = []
        for r, ch in ((R0 * k, CH0 * max(k, 0.8)), (RM * k, CHM * max(k, 0.8)), (R1 * k, CH1 * max(k, 0.8))):
            for w in (-ch / 2, ch / 2):
                V.append((round(hx + r * dx + w * px), hf, round(hu + r * du + w * pu))); ids.append(len(V) - 1)
        i0, i1, m0, m1, t0, t1 = ids
        for col, q in ((BLACK, [i0, i1, m1, m0]), (YELLOW, [m0, m1, t1, t0])):
            F.append((col, q)); F.append((col, q[::-1]))          # both sides
    return V, F


class Props:
    def __init__(s, scale=1):
        s.scale = scale; s.spec = {}; s.later = []; s.calls = []; s.asm = None; s.nv = 0

    def stub(s, a, tag, orig):
        """F0 stub: update, then push [CUR tag] (blades) or the stock disc group, then do_start_interp."""
        s.asm = a
        a.emit(b'\xF0\x00\x9C\x60\xE8'); s.calls.append(a.here()); a.emit(b'\0\0\0\0')
        a.emit(b'\x61\x9D\xF6\x05'); a.abs32('P_MODE'); a.emit(b'\x01\x74\x0C\xFF\x35'); a.abs32('P_CUR_' + tag)
        a.emit(b'\x68'); a.abs32('THUNK'); a.emit(b'\xC3\x68')
        a.abs32(orig[1] if orig[0] == 'lab' else orig)
        a.emit(b'\x68'); a.abs32('THUNK'); a.emit(b'\xC3')

    def emit_tail(s, a, slot):
        V0, _ = blade_frame((0, 0, 0), 60)
        s.nv = len(V0)
        s.tags = [t for t in TAGS if t in s.spec]
        for tag in s.tags:
            sp = s.spec[tag]
            a.label('P_CAP_' + tag); a.emit(sp['cap'] + b'\x1e')
            a.label('P_SPIN_' + tag); a.emit(sp['spin'] + b'\x1e')
            hx, hu, hf = [int(round(v)) for v in sp['hub']]
            # shared draw block: every frame has the same faces (all in the plane fwd = hf, normals +-fwd),
            # only the vertex positions change, so a frame = 82 load + jump here
            V, F = blade_frame((hx, hu, hf), 60, s.scale)
            a.label('P_DRAW_' + tag)
            lA, lB, lE = a.new(), a.new(), a.new()
            a.emit(b'\x6C\x00' + struct.pack('<hh', 10, hf)); a.rel(lA, 2); a.rel(lB, 2); a.emit(b'\x38'); a.rel(lE, 2)
            a.label(lA); a.emit(b'\x12\x00'); a.rel('P_CAP_' + tag, 2)
            for col, q in F:
                fb = bytearray(fbytes(0x461, col, [slot + i for i in q], [V[i] for i in q]))
                nrm = struct.unpack_from('<3h', fb, 5); assert nrm[0] == 0 and nrm[1] == 0 and abs(nrm[2]) == 32767, nrm
                struct.pack_into('<3h', fb, 11, hx, hu, hf)
                a.emit(bytes(fb))
            a.emit(b'\x1e')
            a.label(lB); a.emit(b'\x12\x00'); a.rel('P_SPIN_' + tag, 2); a.emit(b'\x1e')
            a.label(lE); a.emit(b'\x1e')
            for k in range(NFR):
                V, F = blade_frame((hx, hu, hf), 60 + k * 120 / NFR, s.scale)
                a.label('P_FR_%s_%d' % (tag, k))
                a.emit(b'\x82\x00' + struct.pack('<HH', len(V), slot * 8) + b''.join(struct.pack('<3h', *v) for v in V))
                a.emit(b'\x38'); a.rel('P_DRAW_' + tag, 2)
        # tables (aligned)
        while a.here() % 4: a.emit(b'\x00')
        for tag in s.tags:
            a.label('P_FT_' + tag)
            for k in range(NFR): a.abs32('P_FR_%s_%d' % (tag, k))
        for tag in s.tags:
            a.label('P_CUR_' + tag); a.abs32('P_FR_%s_0' % tag)
        a.label('P_MODE'); a.emit(bytes(4))
        a.label('P_TBL'); a.emit(bytes(32 * 16))
        a.label('P_UPD')
        here = a.here() + 5
        rel = lambda l: a.lab[l] - here
        a.emit(asm(s.update_src(rel)))

    def update_src(s, rel):
        wmax = U(FULL_REV)
        acc = max(1, round(wmax / (SPIN_UP_S * 256)))
        dec = max(1, round(wmax / (SPIN_DOWN_S * 256)))
        show = U(SHOW_REV)
        agl = (REST_AGL + 8) << 8
        wr = []
        for tag in s.tags:
            wr.append(f"""mov ecx, eax
        add ecx, {PHASE[tag]}
        and ecx, {NFR - 1}
        mov ecx, dword ptr [ebx + ecx*4 + {rel('P_FT_' + tag)}]
        mov dword ptr [ebx + {rel('P_CUR_' + tag)}], ecx""")
        wr = "\n        ".join(wr)
        return f"""
        call here
    here:
        pop ebx
        mov byte ptr [ebx + {rel('P_MODE')}], 0
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz done
        cmp cx, word ptr [0x553838]
        jae done
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz done
        cmp byte ptr [esi], 4
        jne done
        xor edx, edx
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {agl}
        jg run
        cmp word ptr [esi + 0xe], 0
        je stopd
        cmp dword ptr [esi + 0x1ee], {P_MIN << 8}
        jl stopd
    run:
        inc edx
    stopd:
        mov edi, ecx
        and edi, 31
        shl edi, 4
        lea edi, [ebx + edi + {rel('P_TBL')}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne init
        mov ebp, eax
        sub ebp, dword ptr [edi + 4]
        cmp ebp, 256
        ja init
        mov dword ptr [edi + 4], eax
        mov eax, dword ptr [edi + 12]
        test edx, edx
        jz slow
        mov esi, ebp
        imul esi, esi, {acc}
        add eax, esi
        cmp eax, {wmax}
        jle stw
        mov eax, {wmax}
        jmp stw
    slow:
        mov esi, ebp
        imul esi, esi, {dec}
        sub eax, esi
        jns stw
        xor eax, eax
    stw:
        mov dword ptr [edi + 12], eax
        imul eax, ebp
        sar eax, 8
        add dword ptr [edi + 8], eax
        jmp outp
    init:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov dword ptr [edi + 8], 0
        neg edx
        and edx, {wmax}
        mov dword ptr [edi + 12], edx
    outp:
        mov eax, dword ptr [edi + 8]
        and eax, 0xffff
        imul eax, eax, {3 * NFR}
        shr eax, 16
        {wr}
        mov eax, dword ptr [edi + 12]
        cmp eax, {show}
        jge done
        mov byte ptr [ebx + {rel('P_MODE')}], 1
    done:
        ret
    """

    def fix_update(s, blk, tail):
        for p in s.calls:
            struct.pack_into('<i', blk, p, s.asm.lab['P_UPD'] - (p + 4))
