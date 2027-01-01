#!/usr/bin/env python3
"""Static-at-rest gap fix for FOLDING wing panels (two rest states: spread AND folded), Kuoyi 2026-12-08, F6F.

stable_part.py skipped the F6F wing folds: the folding panel holds x86 (the store-kind jump table and the rocket-pod
slide that writes the pod C4's fwd every frame) and has two rest poses.  This tool, per wing C4 W (hinge pos HP, live
heading/pitch written by the fold x86):

  * spread static: the panel part P is rewritten in place into the parent frame (pure translation by HP: vertices,
    plane points, plane nodes, nested store C4 positions); the pod-slide x86 constant gets + HP.fwd.
  * folded static: a TWIN of P emitted in the model frame at the folded angles (vertices / normals / plane points /
    BSP nodes rotated, nested store C4s get pos R*pos+HP and the fold rotation, the pod baked at its full-fold slide,
    the store jump table copied with its own table).
  * moving: D (copy of W, live angles) -> wrapper `HDR + C4(-HP, 0) -> P` (P is in the parent frame now).
  * gate (x86, W's first 7 bytes become `F0 00 E8 rel32`): all angles within +-T of 0 -> P; within +-T of the folded
    angles -> twin; else D.

Usage: fold_static.py IN.SH OUT.SH c4hex[,c4hex] fold_hdg_units fold_pitch_units [fold_roll_units]
       (hdg and roll signs as on the RIGHT wing i.e. the C4 with +x pos; the left one uses -hdg / -roll).
       FS_LEFT=h,p,r env: the LEFT wing's folded angles as given (asymmetric folds, S-3 Viking).
       ZERO21 (2026-12-09): roll added for the Zero's wing tips, which fold straight up about a fwd hinge (roll 90 deg).   SP_FORCE=dyn builds a test file whose gate always moves.
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, insert_blocks
import stable_part as SP

T = SP.T
GROW_NEED = 6000          # bytes of new CODE this tool may add (F6F: ~4 KB)
FORCE = os.environ.get('SP_FORCE', '')
h16, H16 = SP.h16, SP.H16


def thunk_of(c, CB, sig):
    cnt = {}
    for i in range(sig - 6):
        if c[i] == 0x68 and c[i + 5] == 0xC3:
            v = struct.unpack_from('<I', c, i + 1)[0] - CB
            if sig <= v < len(c): cnt[v] = cnt.get(v, 0) + 1
    return CB + max(cnt, key=cnt.get)


TABLES = set()


def table_len(c, CB, tb):
    j = 0
    while True:
        if j and tb + 4 * j in TABLES: return j
        v = struct.unpack_from('<I', c, tb + 4 * j)[0]
        if not CB <= v < CB + tb: return j
        j += 1


def scan_tables(c, CB):
    for i in range(len(c) - 20):
        if c[i] == 0xF0 and c[i + 1] == 0 and c[i + 2:i + 5] == b'\x0f\xb6\x05' and c[i + 9:i + 12] == b'\xff\x34\x85':
            TABLES.add(struct.unpack_from('<I', c, i + 12)[0] - CB)


def f0_kind(c, p, CB):
    """classify an F0 block inside a panel part"""
    b = bytes(c[p + 2:p + 80])
    # jump table: movzx eax, byte [K]; push dword [eax*4 + TB]; push thunk; ret
    if b[:3] == b'\x0f\xb6\x05' and b[7:10] == b'\xff\x34\x85' and b[14] == 0x68 and b[19] == 0xC3:
        K, TB, TK = struct.unpack_from('<I', b, 3)[0], struct.unpack_from('<I', b, 10)[0], struct.unpack_from('<I', b, 15)[0]
        return dict(kind='table', K=K, TB=TB, TK=TK)
    # pod slide: call $+5; pop ebx; add ebx, imm32; mov ax, [FOLDP]; movsx eax, ax; imul eax, eax, S; sar eax, 10;
    #            neg eax; add eax, C; mov [ebx+6], ax; push back; push thunk; ret
    if b[:6] == b'\xe8\x00\x00\x00\x00\x5b' and b[6:8] == b'\x81\xc3':
        add = struct.unpack_from('<i', b, 8)[0]
        q = 12
        assert b[q:q + 2] == b'\x66\xa1', b[q:q + 2].hex(); FP = struct.unpack_from('<I', b, q + 2)[0]; q += 6
        assert b[q:q + 3] == b'\x0f\xbf\xc0'; q += 3
        assert b[q:q + 2] == b'\x6b\xc0'; S = b[q + 2]; q += 3
        assert b[q:q + 3] == b'\xc1\xf8\x0a'; q += 3
        assert b[q:q + 2] == b'\xf7\xd8'; q += 2
        assert b[q] == 0x05; C = struct.unpack_from('<i', b, q + 1)[0]; cpos = p + 2 + q + 1; q += 5
        assert b[q:q + 4] == b'\x66\x89\x43\x06'; q += 4
        assert b[q] == 0x68; back = struct.unpack_from('<I', b, q + 1)[0] - CB; q += 5
        assert b[q] == 0x68 and b[q + 5] == 0xC3
        rec = (p + 2 + 5) + add       # pop ebx = address after the call (VA - CB = offset)
        return dict(kind='slide', S=S, C=C, cpos=cpos, back=back, rec=rec, FP=FP)
    # A6_7 wingtip speed brake switch (a7_fold ALT): cmp word [K], imm8; jne +11; push A; push thunk; ret;
    #                                               push B; push thunk; ret
    if b[:3] == b'\x66\x83\x3d' and b[8:10] == b'\x75\x0b' and b[10] == 0x68 and b[20] == 0xC3 and b[21] == 0x68 and b[31] == 0xC3:
        K = struct.unpack_from('<I', b, 3)[0]
        A, TK, B = (struct.unpack_from('<I', b, o)[0] for o in (11, 16, 22))
        return dict(kind='switch', K=K, imm=b[7], A=A - CB, B=B - CB, TK=TK)
    # f18_stores loadout stub (F/A-18 outer pylon): push imm32; call R; then a table of i16 offsets from the table
    # start (entry 0 = empty pylon); the routine picks one by the hardpoint's store and bytecode goes on there
    if b[0] == 0x68 and b[5] == 0xE8:
        R = p + 12 + struct.unpack_from('<i', b, 6)[0]; tb = p + 12
        k, mn = 0, 1 << 15
        while 2 * k < mn and k < 128:
            v = h16(c, tb + 2 * k)
            if v > 0: mn = min(mn, v)
            k += 1
        n = mn // 2
        return dict(kind='stub', imm=b[1:5], R=R, tb=tb, ents=[tb + h16(c, tb + 2 * k) for k in range(n)])
    # generic (F/A-18, 2026-12-31): any x86 that ends `push A; push T; ret`.  T = the standard interpreter thunk ->
    # bytecode continues at A; T = another routine (stable_part SP1 gate) -> A is a gated C4 record (static path draws
    # its part, which stable_part rewrote into the parent frame; moving path = A's C4 -> wrapper C4 -> part)
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    ins = []
    for i in md.disasm(bytes(c[p + 2:p + 2 + 1200]), CB + p + 2):
        ins.append(i)
        if i.mnemonic == 'ret': break
    if len(ins) >= 3 and ins[-1].mnemonic == 'ret' and ins[-2].mnemonic == ins[-3].mnemonic == 'push' \
            and ins[-2].bytes[0] == 0x68 and ins[-3].bytes[0] == 0x68:
        A = struct.unpack_from('<I', ins[-3].bytes, 1)[0] - CB; TK = struct.unpack_from('<I', ins[-2].bytes, 1)[0]
        return dict(kind='cont', A=A, TK=TK, gate=(STD_TK[0] is not None and TK != STD_TK[0]))
    raise SystemExit('unknown x86 in panel at %x: %s' % (p, b[:20].hex()))


STD_TK = [None]


# ------------------------------------------------------------------ spread: translate P in place
def translate_part(c, start, pos, CB, log, seen):
    stack = [start]
    nv = 0
    while stack:
        p = stack.pop()
        while p not in seen:
            seen.add(p)
            op = c[p]
            if op == 0x1E: break
            if op == 0x38: stack.append(p + 3 + h16(c, p + 1)); break
            if op not in (0xFC, 0xF6) and c[p + 1] != 0: raise SystemExit('op %02x %02x at %x' % (op, c[p + 1], p))
            if op == 0x00: break
            if op == 0x82:
                n = H16(c, p + 2)
                for k in range(n):
                    q = p + 6 + 6 * k
                    x, f, u = struct.unpack_from('<hhh', c, q)
                    struct.pack_into('<hhh', c, q, x + pos[0], f + pos[2], u + pos[1])
                nv += n; p += 6 + 6 * n; continue
            if op == 0xFC:
                fl = H16(c, p + 1); q = p + 5
                if fl & 0x60:
                    q += 6
                    if fl & 0x200:
                        pp = struct.unpack_from('<bbb', c, q); r = [pp[k] + pos[k] for k in range(3)]
                        if any(abs(a) > 127 for a in r): raise SystemExit('plane point out of int8 at %x' % p)
                        struct.pack_into('<bbb', c, q, *r)
                    else:
                        pp = struct.unpack_from('<hhh', c, q); struct.pack_into('<hhh', c, q, *[pp[k] + pos[k] for k in range(3)])
                p += SP.facelen(c, p); continue
            if op == 0xF6: p += 7; continue
            if op in (0x06, 0x0C, 0x0E, 0x10, 0x6C):
                L = {0x06: 18, 0x6C: 10}.get(op, 14)
                if op == 0x06:
                    for k in range(3): struct.pack_into('<h', c, p + 4 + 4 * k, h16(c, p + 4 + 4 * k) - pos[k])
                elif op == 0x6C:
                    ax = {6: 0, 8: 1, 10: 2}[H16(c, p + 2)]
                    struct.pack_into('<h', c, p + 4, h16(c, p + 4) + pos[ax])
                else:
                    axes = {0x0C: (1, 2), 0x0E: (0, 2), 0x10: (0, 1)}[op]
                    for j, ax in enumerate(axes): struct.pack_into('<h', c, p + 4 + 4 * j, h16(c, p + 4 + 4 * j) - pos[ax])
                stack += [p + L - 2 + h16(c, p + L - 4), p + L + h16(c, p + L - 2)]
                p += L; continue
            if op == 0x12: stack.append(p + 4 + h16(c, p + 2)); p += 4; continue
            if op == 0x48: p = p + 4 + h16(c, p + 2); continue
            if op == 0xC4:
                for k in range(3): struct.pack_into('<h', c, p + 2 + 2 * k, h16(c, p + 2 + 2 * k) + pos[k])
                p += 16; continue
            if op == 0xE0: p += 4; continue
            if op == 0xE2: p += 16; continue
            if op == 0xF0:
                k = f0_kind(c, p, CB)
                if k['kind'] == 'switch':
                    stack += [k['A'], k['B']]; log(f'    switch {p:#x} -> {k["A"]:#x} / {k["B"]:#x}'); break
                if k['kind'] == 'cont':
                    A = k['A']
                    if not k['gate']: stack.append(A); break
                    # gated C4 at A (hinge, parent frame) -> wrapper C4 (t = -pivot) -> part (parent frame)
                    assert c[A] == 0xC4, hex(A)
                    if A not in seen:
                        seen.add(A)
                        for kk in range(3): struct.pack_into('<h', c, A + 2 + 2 * kk, h16(c, A + 2 + 2 * kk) + pos[kk])
                        wr = A + 16 + h16(c, A + 14); assert c[wr] == 0xC4, hex(wr)
                        if wr not in seen:
                            seen.add(wr)
                            for kk in range(3): struct.pack_into('<h', c, wr + 2 + 2 * kk, h16(c, wr + 2 + 2 * kk) - pos[kk])
                            stack.append(wr + 16 + h16(c, wr + 14))
                        stack.append(A + 16)
                        log(f'    gated part {A:#x} -> wrapper {wr:#x}')
                    break
                if k['kind'] == 'stub':
                    stack += k['ents']; log(f'    store stub {p:#x}: {len(k["ents"])} kinds'); break
                if k['kind'] == 'table':
                    tb = k['TB'] - CB; j = table_len(c, CB, tb)
                    stack += [struct.unpack_from('<I', c, tb + 4 * i)[0] - CB for i in range(j)]
                    log(f'    jump table {tb:#x}: {j} kinds')
                else:
                    struct.pack_into('<i', c, k['cpos'], k['C'] + pos[2])
                    log(f'    pod slide at {p:#x}: C4 {k["rec"]:#x} fwd const {k["C"]} -> {k["C"] + pos[2]}')
                    stack.append(k['back'])
                break
            raise SystemExit('unsupported op %02x at %x' % (op, p))
    return nv


# ------------------------------------------------------------------ folded: twin in the model frame
class Emit:
    """tiny bytecode assembler: chunks with labels and rel16 / abs32 fixups"""
    def __init__(self):
        self.buf = bytearray(); self.lab = {}; self.fix = []; self.abs = []

    def here(self, name): self.lab[name] = len(self.buf)

    def rel16(self, name, base_off):        # rel16 at current pos, relative to buf offset base_off
        self.fix.append((len(self.buf), name, base_off, 'r')); self.buf += b'\0\0'

    def ext16(self, off_target, base_off):  # rel16 to an offset outside the block (resolved with the block start)
        self.fix.append((len(self.buf), off_target, base_off, 'x')); self.buf += b'\0\0'

    def abs32(self, name):                  # absolute VA of a label (needs a .reloc entry)
        self.fix.append((len(self.buf), name, 0, 'a')); self.buf += b'\0\0\0\0'


def rot_frame(pos, rot):
    return SP.Frame(pos, rot)


def twin(c, CB, start, Fr, body, tk_name, E, pfx, log):
    """emit the part at `start` (original bytes, part frame) as model-frame bytecode under labels pfx+hex"""
    todo, done = [start], set()
    snapped = [0, 0]
    vpos = {}

    def L(a): return '%s%x' % (pfx, a)

    def node_plane(n, o):        # n, o in local (x, up, fwd); returns n', o' in parent
        nn = Fr.vec(n)
        P0 = Fr.vec(o)           # R o
        oo = [P0[k] - Fr.pos[k] for k in range(3)]
        ln = math.sqrt(sum(a * a for a in n)); lnn = math.sqrt(sum(a * a for a in nn)) or 1
        s = max(ln, 4096) / lnn          # keep precision after rotation
        s = min(s, 16000 / max(abs(a) for a in nn))
        return [int(round(a * s)) for a in nn], [int(round(a)) for a in oo]

    while todo:
        p = todo.pop()
        if p in done: continue
        done.add(p)
        E.here(L(p))
        slide = None
        while True:
            op = c[p]
            if op == 0x1E: E.buf += b'\x1e\x00'; break
            if op == 0x38: tgt = p + 3 + h16(c, p + 1); E.buf += b'\x48\x00'; E.rel16(L(tgt), len(E.buf) + 2); todo.append(tgt); break
            if op == 0x00: E.buf += b'\x00\x00'; break
            if op == 0x82:
                n = H16(c, p + 2)
                E.buf += c[p:p + 6]
                for k in range(n):
                    x, f, u = struct.unpack_from('<hhh', c, p + 6 + 6 * k)
                    X, U, Fw = Fr.pt((x, u, f)); pt = (X, Fw, U)
                    r = tuple(int(round(v)) for v in pt)
                    best = min(body, key=lambda b: sum((b[i] - pt[i]) ** 2 for i in range(3)))
                    if sum((best[i] - pt[i]) ** 2 for i in range(3)) <= 0.75 ** 2:
                        if tuple(best) != r: snapped[0] += 1
                        r = tuple(best)
                    snapped[1] += 1
                    E.buf += struct.pack('<hhh', *r)
                    vpos[(H16(c, p + 4) >> 3) + k] = r
                p += 6 + 6 * n; continue
            if op == 0xFC:
                ln = SP.facelen(c, p); rec = bytearray(c[p:p + ln])
                fl = H16(c, p + 1)
                if fl & 0x60:
                    n = struct.unpack_from('<hhh', rec, 5)
                    v = Fr.vec(n); lv = math.sqrt(sum(a * a for a in v)) or 1
                    struct.pack_into('<hhh', rec, 5, *(max(-32767, min(32767, int(round(a * 32767 / lv)))) for a in v))
                    if fl & 0x200:
                        pp = struct.unpack_from('<bbb', rec, 11); r = [int(round(a)) for a in Fr.pt(pp)]
                        if any(abs(a) > 127 for a in r): raise SystemExit('twin plane point out of int8 at %x' % p)
                        struct.pack_into('<bbb', rec, 11, *r)
                    else:
                        pp = struct.unpack_from('<hhh', rec, 11); struct.pack_into('<hhh', rec, 11, *(int(round(a)) for a in Fr.pt(pp)))
                for r_ in split_face(rec, vpos): E.buf += r_
                p += ln; continue
            if op == 0xF6:
                rec = bytearray(c[p:p + 7]); n = struct.unpack_from('<bbb', rec, 4)
                v = Fr.vec(n); lv = math.sqrt(sum(a * a for a in v)) or 1; s = math.sqrt(sum(a * a for a in n))
                struct.pack_into('<bbb', rec, 4, *(max(-127, min(127, int(round(a * s / lv)))) for a in v))
                E.buf += rec; p += 7; continue
            if op in (0x06, 0x0C, 0x0E, 0x10, 0x6C):
                Ln = {0x06: 18, 0x6C: 10}.get(op, 14)
                if op == 0x06:
                    n = [h16(c, p + 2 + 4 * k) for k in range(3)]; o = [h16(c, p + 4 + 4 * k) for k in range(3)]
                elif op == 0x6C:
                    ax = {6: 0, 8: 1, 10: 2}[H16(c, p + 2)]
                    n = [0, 0, 0]; n[ax] = 1; o = [0, 0, 0]; o[ax] = -h16(c, p + 4)
                else:
                    axes = {0x0C: (1, 2), 0x0E: (0, 2), 0x10: (0, 1)}[op]
                    n = [0, 0, 0]; o = [0, 0, 0]
                    for j, ax in enumerate(axes): n[ax] = h16(c, p + 2 + 4 * j); o[ax] = h16(c, p + 4 + 4 * j)
                nn, oo = node_plane(n, o)
                A = p + Ln - 2 + h16(c, p + Ln - 4); B = p + Ln + h16(c, p + Ln - 2)
                b0 = len(E.buf)
                E.buf += b'\x06\x00' + struct.pack('<6h', nn[0], oo[0], nn[1], oo[1], nn[2], oo[2])
                E.rel16(L(A), b0 + 16); E.rel16(L(B), b0 + 18)
                todo += [A, B]
                p += Ln; continue
            if op == 0x12:
                tgt = p + 4 + h16(c, p + 2); E.buf += b'\x12\x00'; E.rel16(L(tgt), len(E.buf) + 2); todo.append(tgt); p += 4; continue
            if op == 0x48:
                tgt = p + 4 + h16(c, p + 2); E.buf += b'\x48\x00'; E.rel16(L(tgt), len(E.buf) + 2); todo.append(tgt); break
            if op == 0xC4:
                pos = struct.unpack_from('<3h', c, p + 2); rot = struct.unpack_from('<3h', c, p + 8)
                if any(rot): raise SystemExit('nested C4 with its own angle at %x' % p)
                if slide and slide['rec'] == p:
                    pos = (pos[0], pos[1], slide['C'] - (slide['S'] * 1024 >> 10))
                np_ = [int(round(a)) for a in Fr.pt(pos)]
                tgt = p + 16 + h16(c, p + 14)
                b0 = len(E.buf)
                E.buf += b'\xc4\x00' + struct.pack('<3h3h', *np_, *Fr.rot)
                E.ext16(tgt, b0 + 16)
                p += 16; continue
            if op == 0xE0: E.buf += c[p:p + 4]; p += 4; continue
            if op == 0xE2: E.buf += c[p:p + 16]; p += 16; continue
            if op == 0xF0:
                k = f0_kind(c, p, CB)
                if k['kind'] == 'slide':
                    slide = k; p = k['back']; continue        # baked: the C4 that follows gets the full-fold slide
                if k['kind'] == 'cont':
                    A = k['A']
                    if not k['gate']: p = A; continue          # x86 dropped (folded = rest), bytecode goes on at A
                    # gated part: folded = at rest -> its static part (parent frame) in the twin, then go on after A
                    wr = A + 16 + h16(c, A + 14); part = wr + 16 + h16(c, wr + 14)
                    b0 = len(E.buf); E.buf += b'\x12\x00'; E.rel16(L(part), b0 + 4); todo.append(part)
                    p = A + 16; continue
                if k['kind'] == 'stub':
                    E.buf += b'\xf0\x00\x68' + k['imm'] + b'\xe8'; E.fix.append((len(E.buf), k['R'], 0, 'c')); E.buf += b'\0\0\0\0'
                    t0 = len(E.buf)
                    for a in k['ents']: E.rel16(L(a), t0); todo.append(a)
                    break
                if k['kind'] == 'switch':
                    E.buf += b'\xf0\x00\x66\x83\x3d'; E.fix.append((len(E.buf), k['K'], 0, 'v')); E.buf += b'\0\0\0\0'
                    E.buf += bytes([k['imm']]) + b'\x75\x0b'
                    for a in (k['A'], k['B']):
                        E.buf += b'\x68'; E.abs32(L(a)); E.buf += b'\x68'; E.abs32(tk_name); E.buf += b'\xc3'
                        todo.append(a)
                    log(f'    twin switch for {p:#x}')
                    break
                tb = k['TB'] - CB
                ents = [struct.unpack_from('<I', c, tb + 4 * i)[0] - CB for i in range(table_len(c, CB, tb))]
                tname = L(p) + 'tb'
                E.buf += b'\xf0\x00\x0f\xb6\x05'; E.fix.append((len(E.buf), k['K'], 0, 'v')); E.buf += b'\0\0\0\0'
                E.buf += b'\xff\x34\x85'
                E.abs32(tname); E.buf += b'\x68'; E.abs32(tk_name); E.buf += b'\xc3'
                if len(E.buf) % 2: E.buf += b'\x90'
                E.here(tname)
                for a in ents: E.abs32(L(a)); todo.append(a)
                E.buf += b'\0\0\0\0' * 2
                log(f'    twin jump table ({len(ents)} kinds) for {p:#x}')
                break
            raise SystemExit('twin: unsupported op %02x at %x' % (op, p))
    return snapped


SPLIT = [0, 0]


def split_face(rec, vpos):
    """rounded twin vertices can make a 4+ corner face concave or twisted (FA filler crash, F6F_9 lesson):
    such faces become ear-clipped triangles (same flags, colour, normal, plane point, UVs)"""
    fl = H16(rec, 1); q = 5
    if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
    k = rec[q]; iw = 2 if fl & 0x400 else 1; uw = (2 if fl & 0x100 else 4) if fl & 4 else 0
    idx = [H16(rec, q + 1 + 2 * j) if iw == 2 else rec[q + 1 + j] for j in range(k)]
    uvs = [bytes(rec[q + 1 + iw * k + uw * j:q + 1 + iw * k + uw * (j + 1)]) for j in range(k)]
    if k < 4 or any(i not in vpos for i in idx): return [bytes(rec)]
    P = [vpos[i] for i in idx]
    cr = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    sub = lambda a, b: tuple(a[i] - b[i] for i in range(3))
    dot = lambda a, b: sum(a[i] * b[i] for i in range(3))
    n = [0, 0, 0]
    for j in range(k):
        cc = cr(P[j], P[(j + 1) % k]); n = [n[i] + cc[i] for i in range(3)]
    L = math.sqrt(dot(n, n))
    if L < 1e-6: return [bytes(rec)]
    n = [a / L for a in n]
    turn = [dot(cr(sub(P[j], P[j - 1]), sub(P[(j + 1) % k], P[j])), n) for j in range(k)]
    d0 = dot(P[0], n); dev = max(abs(dot(p, n) - d0) for p in P)
    if min(turn) >= -0.05 and dev <= 0.5: return [bytes(rec)]
    # ear clipping in the face plane
    ids = list(range(k)); tris = []
    def area2(a, b, c_): return dot(cr(sub(P[b], P[a]), sub(P[c_], P[b])), n)
    def inside(t, a, b, c_):
        return area2(a, b, t) > 0 and area2(b, c_, t) > 0 and area2(c_, a, t) > 0
    guard = 0
    while len(ids) > 3 and guard < 100:
        guard += 1
        for j in range(len(ids)):
            a, b, c_ = ids[j - 1], ids[j], ids[(j + 1) % len(ids)]
            if area2(a, b, c_) <= 1e-6: continue
            if any(inside(t, a, b, c_) for t in ids if t not in (a, b, c_)): continue
            tris.append((a, b, c_)); ids.pop(j); break
        else:
            break
    if len(ids) == 3: tris.append(tuple(ids))
    else: return [bytes(rec)]
    out = []
    for t in tris:
        r = bytearray(rec[:q]) + bytes([3])
        for j in t: r += struct.pack('<H', idx[j]) if iw == 2 else bytes([idx[j]])
        for j in t: r += uvs[j]
        out.append(bytes(r))
    SPLIT[0] += 1; SPLIT[1] += len(out)
    return out


def gate_src(W, D, S, TS, tk, fh, fp, fr=0):
    s = ['add esp, 4', 'push eax',
         f'mov eax, dword ptr [{W + 8:#x}]', f'mov dword ptr [{D + 8:#x}], eax',
         f'mov ax, word ptr [{W + 12:#x}]', f'mov word ptr [{D + 12:#x}], ax']
    if FORCE != 'dyn':
        for f in (8, 10, 12):
            s += [f'mov ax, word ptr [{W + f:#x}]', f'add ax, {T}', f'cmp ax, {2 * T}', 'ja nsp']
        s += ['pop eax', f'push {S:#x}', 'jmp out', 'nsp:']
        for f, r in ((8, fh), (10, fp), (12, fr)):
            s += [f'mov ax, word ptr [{W + f:#x}]', f'sub ax, {r & 0xFFFF}', f'add ax, {T}', f'cmp ax, {2 * T}', 'ja dyn']
        s += ['pop eax', f'push {TS:#x}', 'jmp out']
    s += ['dyn:', 'pop eax', f'push {D:#x}', 'out:', f'push {tk:#x}', 'ret']
    return '\n'.join(s)


def run(src, dst, wings, fh, fp, log=print, fr=0):
    d = bytearray(open(src, 'rb').read())
    pe, secs, code, c = SP.load(d)
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if code['va'] + code['vs'] + GROW_NEED > nxt:
        from f18g_growler import grow_vas
        g = (code['va'] + code['vs'] + GROW_NEED - nxt + 0xFFF) & ~0xFFF
        d = bytearray(grow_vas(d, g))
        pe, secs, code, c = SP.load(d)          # CODE re-read: grow_vas changed the thunk jmp [IAT] values
        log(f'  VA grown {g:#x}')
    CB = code['va']
    sig = bytes(c).rfind(SP.SIG)
    orig = bytes(c)
    tk_old = thunk_of(c, CB, sig); STD_TK[0] = tk_old
    scan_tables(c, CB)
    print('  tables', sorted(hex(t) for t in TABLES))
    # body vertices (model frame) for snapping: every top-level 82 the drawn shape loads
    import json, subprocess
    tj = '/tmp/_fs_targets.json'
    subprocess.run(['node', os.path.join(HERE, 'survey_json.cjs'), src, tj], check=True, capture_output=True)
    body = [tuple(b) for b in json.load(open(tj))['body']]
    items = []
    tseen = set()
    for w in wings:
        assert c[w] == 0xC4 and c[w + 1] == 0 and c[w + 16:w + 18] == b'\0\0', hex(w)
        pos = struct.unpack_from('<3h', c, w + 2)
        part = w + 16 + h16(c, w + 14)
        sgn = 1 if pos[0] > 0 else -1
        rest = (fh * sgn, fp, fr * sgn)
        if sgn < 0 and os.environ.get('FS_LEFT'):      # asymmetric fold (S-3 2026-12-27): left hdg,pitch,roll as given
            rest = tuple(int(v) for v in os.environ['FS_LEFT'].split(','))
        log(f'  wing C4 {w:#x} pos {pos} part {part:#x} folded rot {rest}')
        nv = translate_part(c, part, pos, CB, log, tseen)
        items.append(dict(w=w, pos=pos, part=part, rest=rest, hdr=bytes(c[part - 6:part]), nv=nv))

    def layout(Lb):
        E = Emit()
        tk = tk_old + Lb
        base = CB + sig
        for i, it in enumerate(items):
            pf = 'w%d_' % i
            # wrapper (moving): HDR + C4(-HP, 0) -> P + 00 00
            E.buf += it['hdr']; E.here(pf + 'wrap')
            b0 = len(E.buf); E.buf += b'\xc4\x00' + struct.pack('<3h3h', *[-a for a in it['pos']], 0, 0, 0)
            E.ext16(it['part'], b0 + 16); E.buf += b'\0\0'
            # D: copy of W (live angles copied in) -> wrapper ; 00 00
            E.here(pf + 'D'); b0 = len(E.buf)
            E.buf += b'\xc4\x00' + struct.pack('<3h3h', *it['pos'], 0, 0, 0); E.rel16(pf + 'wrap', b0 + 16); E.buf += b'\0\0'
            # S: spread static = call P ; 00 00
            E.here(pf + 'S'); b0 = len(E.buf); E.buf += b'\x12\x00'; E.ext16(it['part'], b0 + 4); E.buf += b'\0\0'
            # TS: folded static = twin (ends with 00 00)
            E.here(pf + 'TS'); b0 = len(E.buf); E.buf += b'\x12\x00'; E.rel16(pf + 'tw%x' % it['part'], b0 + 4); E.buf += b'\0\0'
            Fr = SP.Frame(it['pos'], it['rest'])
            it['snap'] = twin(bytearray(orig_conv_free(it)), CB, it['part'], Fr, body, 'TK', E, pf + 'tw', lambda s: None)
            if os.environ.get('FS_SIZES'): print('   twin end', i, len(E.buf))
            if len(E.buf) % 2: E.buf += b'\0'
        # gates
        for i, it in enumerate(items):
            pf = 'w%d_' % i
            E.here(pf + 'G')
        return E, tk, base

    # the twin is emitted from the ORIGINAL bytes of the part (part frame)
    def orig_conv_free(it):
        return orig
    # first pass to size the bytecode part
    def build(Lb):
        E, tk, base = layout(Lb)
        lab = dict(E.lab); lab['TK'] = None
        # gates appended after the bytecode, assembled with final addresses
        gates = []
        off = len(E.buf)
        for i, it in enumerate(items):
            pf = 'w%d_' % i
            g = None
            for _ in range(2):
                src_ = gate_src(CB + it['w'], base + lab[pf + 'D'], base + lab[pf + 'S'], base + lab[pf + 'TS'], tk,
                                it['rest'][0], it['rest'][1], it['rest'][2])
                g = SP.asm(src_, base + off)
            lab[pf + 'G'] = off
            rel = []
            for a in [CB + it['w'] + 8, base + lab[pf + 'D'] + 8, CB + it['w'] + 12, base + lab[pf + 'D'] + 12] + \
                     [CB + it['w'] + f for f in (8, 10, 12)] * (0 if FORCE == 'dyn' else 2) + \
                     ([base + lab[pf + 'S'], base + lab[pf + 'TS']] if FORCE != 'dyn' else []) + [base + lab[pf + 'D'], tk]:
                k = g.find(struct.pack('<I', a))
                while k >= 0 and off + k in rel: k = g.find(struct.pack('<I', a), k + 1)
                assert k >= 0, hex(a); rel.append(off + k)
            gates.append((g, rel)); off += len(g)
        blk = bytearray(E.buf); rels = []
        for g, r in gates: blk += g; rels += r
        if len(blk) % 2: blk += b'\x90'
        for at, name, b0, kind in E.fix:
            if kind == 'r':
                v = lab[name] - b0; assert -32768 <= v <= 32767; struct.pack_into('<h', blk, at, v)
            elif kind == 'x':
                v = name - (sig + b0); assert -32768 <= v <= 32767, (hex(name), v); struct.pack_into('<h', blk, at, v)
            elif kind == 'c':          # call rel32 to a routine before the signature
                struct.pack_into('<i', blk, at, name - (sig + at + 4))
            elif kind == 'v':          # an FA variable slot after the signature (A6_7 _PLbrake) moves with the block
                struct.pack_into('<I', blk, at, name + (tk - tk_old if name >= base else 0)); rels.append(at)
            else:
                va = tk if name == 'TK' else base + lab[name]
                struct.pack_into('<I', blk, at, va); rels.append(at)
        return bytes(blk), rels, lab, base

    blk, rels, lab, base = build(0)
    for _ in range(4):
        L0 = len(blk)
        blk, rels, lab, base = build(L0)
        if len(blk) == L0: break
    assert len(blk) == L0
    # W records -> F0 00 E8 rel32 to the gate (the angles at +8.. stay, the fold x86 keeps writing them)
    for i, it in enumerate(items):
        w = it['w']
        if any(CB + w + k in SP.relocs(d, pe, secs) for k in range(-3, 8)): raise SystemExit('reloc in W record')
        c[w:w + 7] = b'\xF0\x00\xE8' + struct.pack('<i', (sig + lab['w%d_G' % i]) - (w + 7))
        log(f'  wing {w:#x}: verts {it["nv"]}, twin snapped {it["snap"][0]}/{it["snap"][1]}')
    log(f'  twin faces split into triangles: {SPLIT[0] // 6} -> {SPLIT[1] // 6} (per build pass)')
    d2 = bytes(d[:code['ro']]) + bytes(c) + bytes(d[code['ro'] + code['vs']:])
    pe2, _, secs2 = pe_sections(d2)
    code2 = next(s for s in secs2 if s['name'] == 'CODE')
    c2 = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
    out = bytearray(insert_blocks(d2, pe2, secs2, code2, c2, sig, blk, rels))
    if len(out) >= 65536: raise SystemExit(f'{len(out)} bytes >= 65536 (block {len(blk)} B, in {len(d)} B)')
    open(dst, 'wb').write(out)
    log(f'{os.path.basename(dst)}: {len(d)} -> {len(out)} bytes, block {len(blk)} B')


if __name__ == '__main__':
    a = sys.argv[1:]
    run(a[0], a[1], [int(x, 16) for x in a[2].split(',')], int(a[3]), int(a[4]), fr=int(a[5]) if len(a) > 5 else 0)
