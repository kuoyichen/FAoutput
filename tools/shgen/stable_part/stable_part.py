#!/usr/bin/env python3
"""Static-at-rest gap fix for moving SH parts (Kuoyi's standing rule 2026-12-07, first done in F35B_5 / F35A_64 /
F35C_10 by tools/shgen/f35/f35_ctl.py STATIC0), as a post-processor for any finished SH.

Why: FA.EXE's C4 handler (0x4D3194) moves the eye into the part frame (eye -= pos, rotate, shift) and draws the part's
vertices relative to that eye, so a C4 part never lands bit-exactly on the body's vertices: a neutral aileron, stab or
spread wing panel shows a thin gap / step against the fixed body.  Drawing the same faces in the MODEL frame (no C4)
puts their corners exactly on the body's vertices.

How (per moving C4 record, in place, small enough for the F/A-18 files that sit near the 65,536-byte limit):
  1. the part's vertices (82), face normals / plane points (FC), shade normals (F6), plane-node offsets (06/0C/0E/10/
     6C) and nested C4 positions are rewritten from the part frame into the parent frame at the rest angles (the C4
     transform with its rest heading / pitch / roll).  The part now IS the static drawing.
  2. moving path: the C4 record keeps its hinge pos and live angles but points to a small wrapper part
     `HDR + C4(t, -rest) -> part + 00 00`, whose inner C4 takes the parent-frame part back to the hinge frame
     (t = -Rrest^-1 * pos).  hinge C4 * wrapper C4 == the old C4 for every angle.
  3. gate (x86): |live angle + wrapper angle| <= T (1 deg) on all three fields -> the bytecode goes straight to the
     part (static, parent frame); otherwise to the C4 (moving).
       * exit mode (the C4 is entered by `push C4; push do_start_interp; ret` at the end of its F0 x86, which also
         wrote the angle): that second push becomes the shared gate's address (its .reloc entry stays valid).
         Needs `00 00` after the C4 record, since the static path jumps into the part (its 1E returns).
       * overwrite mode (the C4 is reached by bytecode: calls, node branches or fall-through): the first 7 bytes of
         the C4 record become `F0 00 E8 rel32 -> per-part gate`; that gate copies the live angles into a C4 copy and
         pushes either the copy or a static block (12 call part + continuation).
Rest angles come from the emulator (tools/sh_flow.js, AI level flight); vertices whose rest position is not an integer
(parts with a rest heading) are rounded and snapped onto a body vertex within SNAP units.

Usage: python3 stable_part.py IN.SH OUT.SH TARGETS.json [c4hex ...]    (TARGETS.json from survey_json.cjs)
"""
import json, math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from sh_subdivide import pe_sections, insert_blocks
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
T = int(os.environ.get('SP_T', 182))          # 1 deg in C4 units
COMPACT = os.environ.get('SP_COMPACT') == '1'
# SP_AT=a-b (hex CODE offsets): put the new block into a dead span instead of growing CODE (F/A-18 family: the old
# wing-panel part left by f18_ctlsurf, ~1 KB, found by remove_dead/tools/shreach.py; keep clear of the fold x86's
# 128-byte state table that precedes it).  Its stale .reloc entries are dropped.
AT = tuple(int(x, 16) for x in os.environ['SP_AT'].split('-')) if os.environ.get('SP_AT') else None
SNAP = 1.2
FPOS = {}
FACES = []                                    # (offset, i16 face record) moved into the block
MOVED = [0]
SLID = [0]                                    # plane points slid along their plane into the int8 box
SLIDE_ERR = float(os.environ.get("SP_SLIDE_ERR", 1.0))
h16 = lambda c, a: struct.unpack_from('<h', c, a)[0]
H16 = lambda c, a: struct.unpack_from('<H', c, a)[0]


# ---------------------------------------------------------------- transforms (same conventions as tools/sh_flow.js)
def rot_deg(v, hdg, pitch, roll):
    """v = (x, up, fwd)"""
    x, y, z = v
    r, p, hh = math.radians(roll), -math.radians(pitch), math.radians(hdg)
    x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
    y, z = y * math.cos(p) - z * math.sin(p), y * math.sin(p) + z * math.cos(p)
    return (x * math.cos(hh) + z * math.sin(hh), y, -x * math.sin(hh) + z * math.cos(hh))


class Frame:
    """C4 frame: pos (x, up, fwd), rot (hdg, pitch, roll) in C4 units"""
    def __init__(self, pos, rot):
        self.pos, self.rot = tuple(pos), tuple(rot)
        self.deg = tuple(a * 360 / 65536 for a in rot)
        self.zero = not any(rot)

    def vec(self, v):                      # direction (x, up, fwd) -> parent
        return rot_deg(v, *self.deg)

    def pt(self, v):                       # point (x, up, fwd) -> parent
        r = self.vec(v)
        return tuple(self.pos[k] + r[k] for k in range(3))

    def inv_vec(self, v):                  # parent direction -> local (numerical inverse of the rotation)
        ex, ey, ez = self.vec((1, 0, 0)), self.vec((0, 1, 0)), self.vec((0, 0, 1))
        return tuple(sum(v[k] * e[k] for k in range(3)) for e in (ex, ey, ez))


# ---------------------------------------------------------------- file helpers
def load(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    return pe, secs, code, c


def relocs(d, pe, secs):
    rel = next(s for s in secs if s['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 8 * 5)
    out, p = set(), rel['ro'] + (rva - rel['va'])
    end = p + rsz
    while p < end:
        page, sz = struct.unpack_from('<II', d, p)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, p + 8 + 2 * k)[0]
            if e >> 12: out.add(page + (e & 0xFFF))
        p += sz
    return out


def write_relocs(d, pe, secs, drop, add):
    """rebuild .reloc in place: entries whose RVA is in `drop` (a range) removed, `add` (RVAs) added"""
    rel = next(s for s in secs if s['name'] == '.reloc')
    rdir = pe + 24 + 96 + 8 * 5
    rva, rsz = struct.unpack_from('<II', d, rdir)
    ents = sorted({r for r in relocs(d, pe, secs) if not drop[0] <= r < drop[1]} | set(add))
    pages = {}
    for r in ents: pages.setdefault(r & ~0xFFF, []).append((3 << 12) | (r & 0xFFF))
    tbl = bytearray()
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        tbl += struct.pack('<II', pg, 8 + 2 * len(es)) + b''.join(struct.pack('<H', e) for e in es)
    if (rva - rel['va']) + len(tbl) > min(rel['rs'], rel['vs']): raise SystemExit('.reloc table does not fit')
    o = rel['ro'] + (rva - rel['va'])
    d[o:o + max(rsz, len(tbl))] = b'\0' * max(rsz, len(tbl))
    d[o:o + len(tbl)] = tbl
    struct.pack_into('<I', d, rdir + 4, len(tbl))


def facelen(c, p):
    fl = H16(c, p + 1); q = p + 5
    if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
    k = c[q]; q += 1 + (2 * k if fl & 0x400 else k)
    if fl & 4: q += k * (2 if fl & 0x100 else 4)
    return q - p


class Fail(Exception):
    pass


# ---------------------------------------------------------------- part conversion (in place)
def x86_targets(c, p, CB):
    """bytecode addresses an F0 block inside a part hands back to: `push imm32` (not the thunk) and jump tables
    `push dword [reg*4 + table]` (entries read while they point into CODE).  Anything that writes memory -> Fail."""
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.detail = True
    sig = bytes(c).rfind(SIG)
    out, pushes = [], []
    for ins in md.disasm(bytes(c[p + 2:p + 200]), CB + p + 2):
        m, o = ins.mnemonic, ins.op_str
        if m == 'ret': break
        if m == 'push' and ins.bytes[0] == 0x68: pushes.append(struct.unpack_from('<I', ins.bytes, 1)[0]); continue
        if m == 'push' and ins.bytes[:2] == b'\xff\x34':
            tb = struct.unpack_from('<I', ins.bytes, 3)[0] - CB
            k = 0
            while 0 <= tb + 4 * k < sig:
                v = struct.unpack_from('<I', c, tb + 4 * k)[0] - CB
                if not 0 <= v < sig: break
                out.append(v); k += 1
            if not k: raise Fail('empty jump table at %x' % p)
            continue
        if m in ('movzx', 'movsx', 'cmp', 'test', 'pushfd', 'pushal', 'popal', 'popfd') or m.startswith('j'): continue
        if m == 'mov' and not o.startswith(('byte ptr [', 'word ptr [', 'dword ptr [')): continue
        raise Fail('x86 in part at %x: %s %s' % (p, m, o))
    else:
        raise Fail('x86 without ret at %x' % p)
    out += [v - CB for v in pushes[:-1] if 0 <= v - CB < sig]       # the last push is do_start_interp
    return out

def convert_part(c, start, F, body, snap, done, CB):
    """rewrite the bytecode reached from `start` (the C4 part) from frame-F coordinates into parent coordinates."""
    stack, seen = [start], set()
    tr = not F.zero
    snaps = [0, 0]
    while stack:
        p = stack.pop()
        while True:
            if p in seen: break
            if p in done: raise Fail('code shared with another converted part at %x' % p)
            seen.add(p)
            op = c[p]
            if op == 0x1E: break
            if op == 0x38: stack.append(p + 3 + h16(c, p + 1)); break
            if op != 0xFC and op != 0xF6 and c[p + 1] != 0: raise Fail('op %02x %02x at %x' % (op, c[p + 1], p))
            if op == 0x00: break
            if op == 0x82:
                n = H16(c, p + 2)
                for k in range(n):
                    q = p + 6 + 6 * k
                    x, f, u = struct.unpack_from('<hhh', c, q)
                    X, U, Fw = F.pt((x, u, f))
                    pt = (X, Fw, U)                                 # (x, fwd, up)
                    r = tuple(int(round(v)) for v in pt)
                    if tr and snap:
                        best = min(body, key=lambda b: sum((b[i] - pt[i]) ** 2 for i in range(3)), default=None)
                        if best is not None and sum((best[i] - pt[i]) ** 2 for i in range(3)) <= SNAP ** 2:
                            if tuple(best) != r: snaps[0] += 1
                            r = tuple(best)
                    snaps[1] += 1
                    struct.pack_into('<hhh', c, q, *r)
                p += 6 + 6 * n; continue
            if op == 0xFC:
                fl = H16(c, p + 1); q = p + 5
                if fl & 0x60:
                    n = struct.unpack_from('<hhh', c, q)
                    if tr:
                        v = F.vec(n); L = math.sqrt(sum(a * a for a in v)) or 1
                        struct.pack_into('<hhh', c, q, *(max(-32767, min(32767, int(round(a * 32767 / L)))) for a in v))
                    q += 6
                    if fl & 0x200:
                        pp = struct.unpack_from('<bbb', c, q)
                        P = F.pt(pp); r = [int(round(a)) for a in P]
                        if any(abs(a) > 127 for a in r):
                            # 2026-12-31 (B24/LANCA ailerons at x = +-145): the plane point only has to lie on the
                            # face plane, so slide it along the plane into the int8 box: clamp the two axes with the
                            # smaller normal components, solve the axis with the largest one from n.P = n.P'
                            nv = F.vec(n) if tr else n
                            k = max(range(3), key=lambda i: abs(nv[i]))
                            d0 = sum(nv[i] * P[i] for i in range(3))
                            q2 = [max(-127, min(127, P[i])) for i in range(3)]
                            q2[k] = (d0 - sum(nv[i] * q2[i] for i in range(3) if i != k)) / nv[k]
                            r = [int(round(a)) for a in q2]
                            err = abs(sum(nv[i] * r[i] for i in range(3)) - d0) / math.sqrt(sum(a * a for a in nv))
                            r = [max(-128, min(127, a)) for a in r]
                            err = abs(sum(nv[i] * r[i] for i in range(3)) - d0) / math.sqrt(sum(a * a for a in nv))
                            if err > SLIDE_ERR:
                                # no point of the plane fits int8 (aileron tip cap at x = 163): move the face into
                                # the new block as an i16-plane-point record, `12 call it` + `38 skip` in place
                                ln = facelen(c, p)
                                if ln < 7: raise Fail('plane point %s out of int8 range at %x' % (r, p))
                                rec = bytearray(c[p:q]) + struct.pack('<hhh', *(int(round(a)) for a in P)) + c[q + 3:p + ln]
                                struct.pack_into('<H', rec, 1, fl & ~0x200)
                                FACES.append((p, bytes(rec) + b'\x1e'))
                                c[p:p + ln] = b'\x12\x00\0\0\x38' + struct.pack('<h', ln - 7) + b'\x1e' * (ln - 7)
                                MOVED[0] += 1
                                p += ln; continue
                            SLID[0] += 1
                        struct.pack_into('<bbb', c, q, *r)
                    else:
                        pp = struct.unpack_from('<hhh', c, q)
                        struct.pack_into('<hhh', c, q, *(int(round(a)) for a in F.pt(pp)))
                p += facelen(c, p); continue
            if op == 0xF6:
                if tr:
                    n = struct.unpack_from('<bbb', c, p + 4)
                    v = F.vec(n); L = math.sqrt(sum(a * a for a in v)) or 1
                    s = math.sqrt(sum(a * a for a in n))
                    struct.pack_into('<bbb', c, p + 4, *(max(-127, min(127, int(round(a * s / L)))) for a in v))
                p += 7; continue
            if op in (0x06, 0x0C, 0x0E, 0x10, 0x6C):
                L = {0x06: 18, 0x6C: 10}.get(op, 14)
                if tr and op != 0x06: raise Fail('plane node in a rotated-rest part at %x' % p)
                if op == 0x06 and tr:
                    # 2026-12-31 (HALI ailerons): general plane node = 3 x (n_k i16, p_k i16), k = x, up, fwd:
                    # rotate n like a face normal (same length), point -> parent frame
                    nn = [h16(c, p + 2 + 4 * k) for k in range(3)]
                    pp = [h16(c, p + 4 + 4 * k) for k in range(3)]
                    v = F.vec(nn); L0 = math.sqrt(sum(a * a for a in nn)); Lv = math.sqrt(sum(a * a for a in v)) or 1
                    P2 = F.pt([-a for a in pp])          # the node stores -point: side = sum n_k (eye_k + p_k)
                    for k in range(3):
                        struct.pack_into('<h', c, p + 2 + 4 * k, max(-32767, min(32767, int(round(v[k] * L0 / Lv)))))
                        struct.pack_into('<h', c, p + 4 + 4 * k, -int(round(P2[k])))
                elif op == 0x06:
                    for k in range(3):
                        struct.pack_into('<h', c, p + 4 + 4 * k, h16(c, p + 4 + 4 * k) - F.pos[k])
                elif op == 0x6C:
                    ax = {6: 0, 8: 1, 10: 2}[H16(c, p + 2)]
                    struct.pack_into('<h', c, p + 4, h16(c, p + 4) + F.pos[ax])
                else:
                    axes = {0x0C: (1, 2), 0x0E: (0, 2), 0x10: (0, 1)}[op]
                    for j, ax in enumerate(axes):
                        struct.pack_into('<h', c, p + 4 + 4 * j, h16(c, p + 4 + 4 * j) - F.pos[ax])
                stack += [p + L - 2 + h16(c, p + L - 4), p + L + h16(c, p + L - 2)]
                p += L; continue
            if op == 0x12: stack.append(p + 4 + h16(c, p + 2)); p += 4; continue
            if op == 0x48: stack.append(p + 4 + h16(c, p + 2)); break
            if op == 0xC4:
                if tr: raise Fail('nested C4 in a rotated-rest part at %x' % p)
                for k in range(3): struct.pack_into('<h', c, p + 2 + 2 * k, h16(c, p + 2 + 2 * k) + F.pos[k])
                p += 16; continue
            if op == 0xE0: p += 4; continue                     # insignia selector (no coordinates)
            if op == 0xE2: p += 16; continue                    # texture name (back to the plane PIC after a decal)
            if op == 0xF0:                                      # x86 that only picks where the bytecode goes on
                stack += x86_targets(c, p, CB); break
            raise Fail('unsupported op %02x at %x' % (op, p))
    done |= seen
    return snaps


# ---------------------------------------------------------------- x86
_ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32)


def asm(src, va):
    """keystone encodes `push 0xff80..0xffff` as push imm8 (sign-extended): emit every push imm32 by hand"""
    import re
    vals = []
    def ph(m):
        vals.append(int(m.group(1), 0)); return 'push 0x7f7f%04x' % (len(vals) - 1)
    src = re.sub(r'push (0x[0-9a-fA-F]+|\d+)\b', ph, src)
    b = bytes(_ks.asm(src, va)[0])
    for i, v in enumerate(vals):
        k = b.find(b'\x68' + struct.pack('<I', 0x7f7f0000 + i)); assert k >= 0
        b = b[:k + 1] + struct.pack('<I', v) + b[k + 5:]
    return b


def shared_gate(va, tk, fields):
    """[esp] = C4 VA.  static -> [esp] = wrapper + 18 (S: part + continuation)"""
    s = ['push eax', 'push edx', 'push ecx', 'mov eax, dword ptr [esp+12]',
         'movsx edx, word ptr [eax+14]', 'lea edx, [eax+edx+16]']
    for f in fields:
        s += [f'mov cx, word ptr [eax+{f}]', f'add cx, word ptr [edx+{f}]', f'add cx, {T}', f'cmp cx, {2 * T}', 'ja dyn']
    s += ['lea eax, [edx+18]', 'mov dword ptr [esp+12], eax',
          'dyn:', 'pop ecx', 'pop edx', 'pop eax', f'push {tk:#x}', 'ret']
    b = asm('\n'.join(s), va)
    k = b.rfind(b'\x68' + struct.pack('<I', tk)); assert k >= 0
    return b, [k + 1]


def compact_gate(va, tk, field):
    """SP_COMPACT (files at the size limit): one moving field, rest 0; static -> the inner C4's part"""
    s = ['push eax', 'push edx', 'mov eax, dword ptr [esp+8]',
         f'cmp word ptr [eax+{field}], {T}', 'jg dyn', f'cmp word ptr [eax+{field}], {-T}', 'jl dyn',
         'movsx edx, word ptr [eax+14]', 'lea eax, [eax+edx+16]',
         'movsx edx, word ptr [eax+14]', 'lea eax, [eax+edx+16]', 'mov dword ptr [esp+8], eax',
         'dyn:', 'pop edx', 'pop eax', f'push {tk:#x}', 'ret']
    b = asm('\n'.join(s), va)
    k = b.rfind(b'\x68' + struct.pack('<I', tk)); assert k >= 0
    return b, [k + 1]


def own_gate(va, tk, c4va, wva, dva, sva, fields):
    """entered by `call` from the overwritten C4 record, or by `ret` from an exit that pushed the C4 (both leave one
    dword on the stack): copy the live angles into the copy D, then static S or D"""
    s = ['add esp, 4', 'push eax',
         f'mov eax, dword ptr [{c4va + 8:#x}]', f'mov dword ptr [{dva + 8:#x}], eax',
         f'mov ax, word ptr [{c4va + 12:#x}]', f'mov word ptr [{dva + 12:#x}], ax']
    for f in fields:
        s += [f'mov ax, word ptr [{c4va + f:#x}]', f'add ax, word ptr [{wva + f:#x}]', f'add ax, {T}', f'cmp ax, {2 * T}', 'ja dyn']
    s += ['pop eax', f'push {sva:#x}', 'jmp out', 'dyn:', 'pop eax', f'push {dva:#x}', 'out:', f'push {tk:#x}', 'ret']
    b = asm('\n'.join(s), va)
    rel = []
    for a in [c4va + 8, dva + 8, c4va + 12, dva + 12] + [x for f in fields for x in (c4va + f, wva + f)] + [sva, dva, tk]:
        k = b.find(struct.pack('<I', a))
        while k >= 0 and k in rel: k = b.find(struct.pack('<I', a), k + 1)
        assert k >= 0, hex(a); rel.append(k)
    return b, rel


# ---------------------------------------------------------------- main
def find_exits(c, CB, c4):
    va = struct.pack('<I', CB + c4); out = []
    i = c.find(va)
    while i >= 0:
        if c[i - 1] == 0x68 and c[i + 4] == 0x68 and c[i + 9] == 0xC3: out.append(i + 5)   # offset of the 2nd imm32
        i = c.find(va, i + 1)
    return out


def part_refs(c):
    refs = {}
    for p in range(len(c) - 16):
        if c[p] == 0xC4 and c[p + 1] == 0:
            refs.setdefault(p + 16 + h16(c, p + 14), []).append(p)
    return refs


def run(src, dst, tjson, only=None, log=print):
    d = bytearray(open(src, 'rb').read())
    pe, secs, code, c = load(d)
    CB = code['va']
    tail = bytes(c).rfind(SIG)
    rl = relocs(d, pe, secs)
    J = json.load(open(tjson))
    body = [tuple(b) for b in J['body']]
    prefs = part_refs(c)
    done = set()
    items, skipped = [], []
    tks = {}
    for t in J['targets']:
        p = t['c4']
        if only and p not in only: continue
        if not t['ctl'] and not (only and p in only): continue          # fold-only C4s (props, pods) unless named
        try:
            assert c[p] == 0xC4 and c[p + 1] == 0
            part = p + 16 + h16(c, p + 14)
            rest = tuple(t['rest'])
            NOTC4 = {int(x, 16) for x in os.environ.get('SP_NOT_C4', '').split(',') if x}   # byte runs that only look like a C4 (JU88 0x5afb)
            others = [q for q in prefs.get(part, []) if q != p and q not in NOTC4]
            for q in others:      # other C4 records drawing the same part (other paths / LODs): same frame -> same wrapper
                if c[q + 2:q + 14] != c[p + 2:p + 8] + struct.pack('<3h', *rest):
                    raise Fail('part shared with C4 %x in another frame' % q)
            fileval = struct.unpack_from('<3h', c, p + 8)
            for k in range(3):
                if k not in t['moving'] and fileval[k] != rest[k]: raise Fail('fixed angle differs from rest')
            nz = [k for k in range(3) if rest[k]]
            if len(nz) > 1: raise Fail('rest rotation on more than one axis %s' % (rest,))
            pos = struct.unpack_from('<3h', c, p + 2)
            F = Frame(pos, rest)
            exits = find_exits(c, CB, p)
            mode = 'exit' if exits else 'overwrite'
            if mode == 'exit' and abs((AT[0] if AT else tail) + int(os.environ.get('SP_FAR_MARGIN', '400')) - (p + 16)) > 32767: mode = 'exitfar'   # SP_FAR_MARGIN: wrappers sit further than 400 B into the block when there are many parts (YAK9 + flaps 2026-12-17)     # C4 can't reach a wrapper: copy
            for e in exits:
                if CB + e not in rl: raise Fail('exit push without reloc')
                tks[struct.unpack_from('<I', c, e)[0]] = 1
            if mode == 'overwrite' and any(CB + p + k in rl for k in range(-3, 8)): raise Fail('reloc in C4 record')
            c2 = bytearray(c)
            nfaces = len(FACES)
            try: snaps = convert_part(c2, part, F, body, t['parent'] == -1, done, CB)
            except Fail: del FACES[nfaces:]; raise
            c[:] = c2
            # wrapper inner C4: t = -R^-1 pos, rot = -rest
            inv = F.inv_vec(pos)
            tpos = tuple(int(round(-a)) for a in inv)
            items.append(dict(c4=p, part=part, pos=pos, rest=rest, mode=mode, exits=exits, tpos=tpos,
                              hdr=bytes(c[part - 6:part]), moving=t['moving'], cont=bytes(c[p + 16:p + 18]), others=others))
            log(f'  C4 {p:#x} pos {pos} rest {rest} moving {t["moving"]} mode {mode} part {part:#x} '
                f'verts snapped {snaps[0]}/{snaps[1]} inner t {tpos}')
        except Fail as e:
            skipped.append((p, str(e))); log(f'  C4 {p:#x} SKIP: {e}')
    if not items:
        return None, skipped
    if not tks:
        # do_start_interp thunk: the most common `push X; ret` target after the signature
        cnt = {}
        for i in range(tail - 6):
            if c[i] == 0x68 and c[i + 5] == 0xC3:
                v = struct.unpack_from('<I', c, i + 1)[0] - CB
                if tail <= v < len(c): cnt[v] = cnt.get(v, 0) + 1
        tks = {CB + max(cnt, key=cnt.get): 1}
    assert len(tks) == 1, tks
    tk_old = next(iter(tks))
    fields = sorted({8 + 2 * k for it in items for k in range(3)})        # all three angle fields

    B0 = AT[0] if AT else tail            # CODE offset where the new block starts

    def layout(L):
        tk = tk_old + (0 if AT else L)
        tail = B0
        blk = bytearray(); rel = []
        base = CB + tail
        ex = [it for it in items if it['mode'] == 'exit']
        gva = None
        if ex and not COMPACT:
            gva = base
            g, r = shared_gate(gva, tk, fields); rel += [len(blk) + k for k in r]; blk += g
        if COMPACT:
            # wrappers chained: the next wrapper's range header starts with 0 (= the 00 00 that ends this one); the
            # wrapper frame has no vertices of its own, so a 0 x-margin there is harmless
            assert all(it['mode'] == 'exit' and it['cont'] == b'\0\0' and not any(it['rest']) and it['moving'] == [1]
                       for it in items), 'SP_COMPACT needs exit-mode pitch-only parts'
            g, r = compact_gate(base, tk, 10); rel += r; blk += g
            for i, it in enumerate(items):
                blk += it['hdr'] if i == 0 else b'\0\0' + struct.pack('<hh', 128, 128)
                w = len(blk); it['w'] = w
                blk += struct.pack('<BB3h3hh', 0xC4, 0, *it['tpos'], 0, 0, 0, it['part'] - (tail + w + 16))
            blk += b'\0\0'
            if len(blk) % 2: blk += b'\0'
            return bytes(blk), rel, base
        def cont(p):
            """bytecode continuing after the C4 record at p (as the C4 path does)"""
            if c[p + 16:p + 18] == b'\0\0': return b'\0\0', []
            r16 = p + 16 - (tail + len(blk) + 4)
            if -32768 <= r16 <= 32767: return struct.pack('<BBh', 0x48, 0, r16), []
            return b'\xF0\x00\x68' + struct.pack('<I', CB + p + 16) + b'\x68' + struct.pack('<I', tk) + b'\xC3', [len(blk) + 3, len(blk) + 8]
        for it in items:
            # wrapper: HDR + inner C4 + 00 00, then S (static entry the gates push): part + continuation
            blk += it['hdr']
            w = len(blk); it['w'] = w
            relp = it['part'] - (tail + w + 16)    # rel16 from the inner C4 end (offsets inside the new CODE: tail+..)
            if not -32768 <= relp <= 32767: raise Fail('wrapper too far from part')
            blk += struct.pack('<BB3h3hh', 0xC4, 0, *it['tpos'], *[-a for a in it['rest']], relp) + b'\0\0'
            assert len(blk) == w + 18
            p = it['c4']
            if c[p + 16:p + 18] == b'\0\0':
                blk += struct.pack('<BBh', 0x48, 0, it['part'] - (tail + len(blk) + 4))
            else:
                blk += struct.pack('<BBh', 0x12, 0, it['part'] - (tail + len(blk) + 4))
                b, r = cont(p); rel += r; blk += b
            if it['mode'] in ('overwrite', 'exitfar'):
                p = it['c4']
                # D: copy of the C4 record (live angles copied in) -> wrapper; continuation
                dpos = len(blk)
                relw = (tail + w) - (tail + dpos + 16)
                blk += struct.pack('<BB3h3hh', 0xC4, 0, *it['pos'], *it['rest'], relw)
                b, r = cont(p); rel += r; blk += b
                spos = w + 18
                gpos = len(blk); it['g'] = gpos
                g, r = own_gate(base + gpos, tk, CB + p, base + w, base + dpos, base + spos, fields)
                rel += [gpos + k for k in r]; blk += g
        for i, (fp, rec) in enumerate(FACES):           # moved i16 faces (called from the part in place)
            FPOS[i] = len(blk); blk += rec
        if len(blk) % 2: blk += b'\0'
        return bytes(blk), rel, gva
    blk, rel, gva = layout(0)
    L = len(blk)
    for _ in range(3):
        blk, rel, gva = layout(L)
        if len(blk) == L: break
        L = len(blk)
    assert len(blk) == L
    tail = B0
    # point each C4 at its wrapper; overwrite-mode records get the gate call (all before the tail: offsets unchanged)
    for it in items:
        p = it['c4']
        for q in ([p] if it['mode'] != 'exitfar' else []) + it['others']:
            r16 = (tail + it['w']) - (q + 16)
            if not -32768 <= r16 <= 32767: raise SystemExit('C4 %x too far from its wrapper' % q)
            struct.pack_into('<h', c, q + 14, r16)
        if it['mode'] == 'overwrite':
            c[p:p + 7] = b'\xF0\x00\xE8' + struct.pack('<i', (tail + it['g']) - (p + 7))
    for i, (fp, rec) in enumerate(FACES):
        r16 = (tail + FPOS[i]) - (fp + 4)
        if not -32768 <= r16 <= 32767: raise SystemExit('moved face %x too far from the block' % fp)
        struct.pack_into('<h', c, fp + 2, r16)
    if FACES: log(f'  {len(FACES)} faces moved to the block (i16 plane point), {SLID[0]} plane points slid')
    if AT:
        if B0 + L > AT[1]: raise SystemExit(f'block {L} B does not fit the dead span {AT[1] - AT[0]} B')
        c[B0:B0 + L] = blk
        for it in items:
            for e in it['exits']:
                struct.pack_into('<I', c, e, gva if it['mode'] == 'exit' else CB + tail + it['g'])
        out = bytearray(d)
        out[code['ro']:code['ro'] + code['vs']] = c
        write_relocs(out, pe, secs, (CB + AT[0], CB + AT[1]), [CB + B0 + r for r in rel])
    else:
        d2 = bytes(d[:code['ro']]) + bytes(c) + bytes(d[code['ro'] + code['vs']:])
        pe2, _, secs2 = pe_sections(d2)
        code2 = next(s for s in secs2 if s['name'] == 'CODE')
        c2 = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
        out = bytearray(insert_blocks(d2, pe2, secs2, code2, c2, tail, blk, rel))
        for it in items:
            for e in it['exits']:
                g = gva if it['mode'] == 'exit' else CB + tail + it['g']
                struct.pack_into('<I', out, code['ro'] + e, g)
    if len(out) >= 65536: raise SystemExit(f'{dst}: {len(out)} bytes >= 65536 (FA limit)')
    open(dst, 'wb').write(out)
    log(f'{os.path.basename(dst)}: {len(d)} -> {len(out)} bytes, block {L} B, {len(items)} parts static at rest')
    return items, skipped


if __name__ == '__main__':
    a = sys.argv[1:]
    only = {int(x, 16) for x in a[3:]} or None
    r = run(a[0], a[1], a[2], only)
    if isinstance(r, tuple) and r[0] is None:          # no C4 could be made static (big plane: all parts > 127 units)
        print('no static parts: output = input'); open(a[1], 'wb').write(open(a[0], 'rb').read())
