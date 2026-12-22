#!/usr/bin/env python3
"""Arresting wires drawn on a carrier deck, the Nimitz (CVN68) way, added to a finished ship SH (after wake_curve).

Kuoyi 2026-12-21: "依據尼米茲的經驗，為二戰航艦加上攔截索，一樣四條就好，有同樣的特性，依據SH攔截索的位置擺放，先改 ESSEX 測試"

What it does (same behaviour as CVN68, tools/shgen/cvn/nimz_build.py wire_far/WLOG):
  * 4 wires = deck lines (degenerate FC faces 0x441, always >= 1 pixel), each A-M-B with the middle M 1 vu up
    (a perfectly level line has no scanline and vanishes when seen along the landing line).
  * With an FA.EXE that has the trap roll-out (.nz section, FA_TR4b in FA_HC3B / FA_HJ15..21): the caught wire
    (NZ_WIRE 0x12..0x15) is pulled into a V to the plane's hook (10 vu behind the plane origin along ITS heading),
    and after the roll-out it eases back to straight over 4 s.  Stock EXE: the wires stay straight.
  * Drawn after the whole high-detail ship, only while the eye is above the deck (the hull never hides them then).
  * Wire positions = the SH's own F2 wire boxes 0x12..0x15 (where FA catches the hook), across the deck between the
    box's x limits.  Only the high LOD gets the wires (like CVN68).

How it hooks in: the WASP-container high-LOD wrapper (wake_curve: 12 WAKE | E2 tex | 48 -> high LOD) jumps to a new
block inserted before the F2 table: call the high LOD (F0 absolute jump, it returns), then call the wire stub.

usage: python3 ship_wires.py IN.SH OUT.SH [--x0 X --x1 X]   (x limits in vu; default = the F2 wire box x range)
       python3 ship_wires.py IN.SH OUT.SH --ends "xa,fa,xb,fb;..."   (4 angled wires, 0x12..0x15 order, vu)
"""
import os, sys, struct, math, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'glb2sh'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from shasm import Asm
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
_KS = Ks(KS_ARCH_X86, KS_MODE_32)

CLOCK = 0x552928                     # FA game clock, 1/256 s
EYE = 0x51cdaa                       # eye in model units: i16 x, up, fwd
NZ_SIG, NZ_FLAG, NZ_WIRE, NZ_T0, NZ_PIDX, NZ_PAY = 0x5C5000, 0x5C5800, 0x5C5801, 0x5C5808, 0x5C580C, 0x5C5810
NZ_IMAGE = 0x1C6000                  # SizeOfImage of an EXE that has .nz; smaller = stock: wires stay straight
NZ_SIG4 = 0x58003D80                 # first 4 bytes of .nz (cmp byte ptr [FLAG], 0)
WREC = 4 * 256                       # wire recovery after the trap ends (ticks)
HOOK_AFT = 10                        # hook behind the plane origin (vu), CVN68 v22 (Kuoyi: tip on the hook)
WIRE_COL = 0x9f
NEAR_X, NEAR_F = 120, 400            # the trapped plane must be this close (vu) to THIS ship, else its wires stay straight


def x86(a, src, syms):
    """assemble x86 with symbolic absolute operands (labels) -> each becomes an abs32 + HIGHLOW reloc"""
    dummy = {}; src0 = src
    for i, k in enumerate(syms):
        dummy[k] = 0x5A000000 + 0x10 * i
        src = src.replace('{' + k + '}', hex(dummy[k]))
    src = '\n'.join(l.strip() for l in src.splitlines() if l.strip())
    code = bytes(_KS.asm(src, 0x10000000)[0])
    b0 = len(a.b); a.emit(code)
    for k, v in dummy.items():
        pat = struct.pack('<I', v); i = code.find(pat); assert i >= 0, k
        t, add = syms[k]
        while i >= 0:
            a.abs.append((b0 + i, t, add)); i = code.find(pat, i + 4)


def eye_cull(xw, zlo, zwall, none, show_src, xin=46):
    """x86 source: hide (eax = label `none`) when the eye cannot see the deck lane between walls: eye below the deck
    (up < zlo), or outside the walls (|x| > xw) with the wall's inner top edge (xw, zwall) above the line from the eye
    to the nearest lane point (xin, zlo): (up - zlo) * (xw - xin) < (zwall - zlo) * (|x| - xin). Else run show_src
    (sets eax). Eye = model (vertex) units at EYE (x, up, fwd). Tiger's Claw: the wires/JBD run between the stern side
    blocks / prong rails and are drawn after the whole ship, so without this they showed through them."""
    return f"""
        push edx
        movsx eax, word ptr [{EYE + 2:#x}]
        sub eax, {zlo}
        jl ec_hide
        imul eax, eax, {xw - xin}
        movsx edx, word ptr [{EYE:#x}]
        test edx, edx
        jns ec_abs
        neg edx
    ec_abs:
        cmp edx, {xw}
        jle ec_show
        sub edx, {xin}
        imul edx, edx, {zwall - zlo}
        cmp eax, edx
        jge ec_show
    ec_hide:
        pop edx
        mov eax, {{{none}}}
        jmp ec_go
    ec_show:
        pop edx
        {show_src}
    ec_go:
    """


def f2_wires(c):
    """the SH's F2 wire boxes 0x12..0x15 -> [(id, x0, x1, ztop_world, fcentre_world)] and the deck top"""
    p = 0x12 + struct.unpack_from('<H', c, 0x10)[0]
    q = p + 16
    out = {}
    while c[q] & 0x80:
        op, i, *b = struct.unpack_from('<BB6h', c, q)
        if op == 0xC0 and 0x12 <= i <= 0x15: out[i] = b
        q += 14
    assert len(out) == 4, ('need F2 wire boxes 0x12..0x15', out)
    return out


def wire_far(f, W, zd):
    """W = [(xa, fa), (xb, fb), (xm, fm)] per wire (vu), wires in id order 0x12..0x15"""
    pts = []
    for a_, b_, c_ in W: pts += [(a_[0], a_[1], zd), (b_[0], b_[1], zd), (c_[0], c_[1], zd + 1)]
    line = lambda i, j: struct.pack('<BHH3h3hB3H', 0xFC, 0x441, WIRE_COL, 0, 32767, 0, 0, zd, 0, 3, i, j, j)
    def load_ends():
        f.emit(struct.pack('<BBHH', 0x82, 0, len(pts), 0))
        for x_, f_, z_ in pts: f.emit(struct.pack('<hhh', x_, f_, z_))
    H = len(pts)
    f.label('WNONE'); f.ret()
    f.label('WSTAT'); load_ends()
    for k in range(4): f.emit(line(3 * k, 3 * k + 2)); f.emit(line(3 * k + 2, 3 * k + 1))
    f.ret()
    f.label('WHV'); f.emit(struct.pack('<BBHH', 0x82, 0, 1, H * 8)); f.label('WH'); f.emit(struct.pack('<hhh', 0, 0, zd)); f.ret()
    for k in range(4):
        f.label(f'WDYN{k}'); f.call('WHV'); load_ends()
        for j in range(4):
            m = H if j == k else 3 * j + 2
            f.emit(line(3 * j, m)); f.emit(line(m, 3 * j + 1))
        f.ret()
    f.label('WTAB')
    for k in range(4): f.abs32(f'WDYN{k}')
    f.label('WREST')
    for _, _, c_ in W: f.emit(struct.pack('<2i', *c_))
    f.label('WST'); f.emit(bytes(16))                    # last hook point x, f (vu)
    fmin = min(c_[1] for _, _, c_ in W) - NEAR_F; fmax = max(c_[1] for _, _, c_ in W) + NEAR_F
    f.label('WLOG')
    x86(f, f"""
        pushad
        sub esp, 0x40
        movsx eax, word ptr [{EYE + 2:#x}]
        cmp eax, {zd}
        jl none
        mov eax, dword ptr [0x40003c]
        cmp eax, 0x1000
        jae stat
        cmp dword ptr [eax + 0x400050], {NZ_IMAGE:#x}
        jb stat
        cmp dword ptr [{NZ_SIG:#x}], {NZ_SIG4:#x}
        jne stat
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz stat
        movzx eax, byte ptr [{NZ_WIRE:#x}]
        sub eax, 0x12
        cmp eax, 3
        ja stat
        mov dword ptr [esp + 0x3c], eax
        mov eax, dword ptr [{CLOCK:#x}]
        sub eax, dword ptr [{NZ_T0:#x}]
        js stat
        cmp byte ptr [{NZ_FLAG:#x}], 0
        jne caught
        sub eax, dword ptr [{NZ_PAY:#x}]
        js stat
        cmp eax, {WREC}
        jae stat
        mov ebx, dword ptr [esp + 0x3c]
        lea ebx, [ebx*8 + {{REST}}]
        mov ecx, {WREC}
        sub ecx, eax
        mov eax, dword ptr [{{ST}}]
        sub eax, dword ptr [ebx]
        imul eax, ecx
        cdq
        mov ebp, {WREC}
        idiv ebp
        add eax, dword ptr [ebx]
        mov word ptr [{{H}}], ax
        mov eax, dword ptr [{{ST4}}]
        sub eax, dword ptr [ebx + 4]
        imul eax, ecx
        cdq
        idiv ebp
        add eax, dword ptr [ebx + 4]
        mov word ptr [{{H2}}], ax
        jmp dyn
    caught:
        movzx ecx, word ptr [{NZ_PIDX:#x}]
        mov ebx, dword ptr [ecx*4 + 0x553848]
        test ebx, ebx
        jz stat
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
        mov ecx, dword ptr [ebx + 0x11]
        sub ecx, dword ptr [esi + 0x11]
        sar ecx, 8
        mov dword ptr [esp + 0x20], ecx
        mov ecx, dword ptr [ebx + 0x15]
        sub ecx, dword ptr [esi + 0x15]
        sar ecx, 8
        mov dword ptr [esp + 0x24], ecx
        mov ecx, dword ptr [ebx + 0x19]
        sub ecx, dword ptr [esi + 0x19]
        sar ecx, 8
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
        sar ecx, 17
        movsx eax, word ptr [esp + 12]
        imul eax, dword ptr [esp + 0x20]
        mov ebp, eax
        movsx eax, word ptr [esp + 14]
        imul eax, dword ptr [esp + 0x24]
        add ebp, eax
        movsx eax, word ptr [esp + 16]
        imul eax, dword ptr [esp + 0x28]
        add ebp, eax
        sar ebp, 17
        sub ebp, {HOOK_AFT}
        cmp ecx, {-NEAR_X}
        jl stat
        cmp ecx, {NEAR_X}
        jg stat
        cmp ebp, {fmin}
        jl stat
        cmp ebp, {fmax}
        jg stat
        movsx eax, word ptr [ebx + 0x1d]
        movsx edx, word ptr [esi + 0x1d]
        sub eax, edx
        cwde
        imul eax, eax, {round(HOOK_AFT * 2 * math.pi * 256)}
        sar eax, 24
        sub ecx, eax
        mov word ptr [{{H}}], cx
        mov word ptr [{{H2}}], bp
        mov dword ptr [{{ST}}], ecx
        mov dword ptr [{{ST4}}], ebp
    dyn:
        mov eax, dword ptr [esp + 0x3c]
        mov eax, dword ptr [eax*4 + {{TAB}}]
        jmp out
    none:
        mov eax, {{NONE}}
        jmp out
    stat:
        mov eax, {{STAT}}
    out:
        mov dword ptr [esp + 0x40 + 28], eax
        add esp, 0x40
        popad
        ret
    """, dict(REST=('WREST', 0), ST=('WST', 0), ST4=('WST', 4), H=('WH', 0), H2=('WH', 2), TAB=('WTAB', 0),
              STAT=('WSTAT', 0), NONE=('WNONE', 0)))


def thunk_off(c):
    """FA's own LOD-select F0 in the header: push LOD; push do_start_interp thunk; ret -> thunk CODE offset"""
    for p in range(0x14, 0x80):
        if c[p] == 0x68 and c[p + 5] == 0x68 and c[p + 10] == 0xC3:
            return struct.unpack_from('<I', c, p + 6)[0] - 0x1000
    sys.exit('no LOD-select F0 in the header')


def build(d, x0=None, x1=None, ends=None, extra=None, hide=None):
    """ends = [((xa, fa), (xb, fb))] x 4 in id order 0x12..0x15 (vu): explicit wire ends (angled decks); else across the
    deck at each F2 box centre between x0/x1 (default: the box's x range).
    extra(asm, thunk) (optional, Tiger's Claw JBD): more F0/SH code drawn after the wires (label XTRA = its entry)
    hide = (xw, zlo, zwall) vu (optional, Tiger's Claw): eye_cull() before the wire logic"""
    pe, opt, secs = pe_sections(d)
    names = [s['name'] for s in secs]
    assert names == ['CODE', '.idata', '.reloc', '$$DOSX'], ('WASP container expected', names)
    code = secs[0]
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    hi = 0x8c
    # the high-LOD wrapper (wake_curve): 12 00 rel | E2 tex | 48 00 rel -> high LOD entry (<= its 82 block at 0x8c)
    WR = [p for p in range(len(c) - 24) if c[p:p + 2] == b'\x12\x00' and c[p + 4:p + 6] == b'\xE2\x00'
          and c[p + 20:p + 22] == b'\x48\x00' and p + 24 + struct.unpack_from('<h', c, p + 22)[0] <= hi]
    assert len(WR) == 1, ('high-LOD wake wrapper not found (run wake_curve first)', WR)
    wr = WR[0]
    hi = wr + 24 + struct.unpack_from('<h', c, wr + 22)[0]   # high-LOD entry (ops before its 82 block)
    BOX = f2_wires(c)
    zd = (BOX[0x13][2] - 4) // 4                       # box z = deck top + 4 .. +48 (world = vu x 4)
    W = []
    if ends:
        for (xa, fa), (xb, fb) in ends:
            W.append(((round(xa), round(fa)), (round(xb), round(fb)), (round((xa + xb) / 2), round((fa + fb) / 2))))
    for i in ((0x12, 0x13, 0x14, 0x15) if not ends else ()):
        bx0, bx1, z0, z1, f0, f1 = BOX[i]
        fm = (f0 + f1) / 8.0
        xa = x0 if x0 is not None else bx0 / 4.0
        xb = x1 if x1 is not None else bx1 / 4.0
        W.append(((round(xa), round(fm)), (round(xb), round(fm)), (round((xa + xb) / 2), round(fm))))
    f2t = 0x12 + struct.unpack_from('<H', c, 0x10)[0]
    th0 = thunk_off(c)
    assert th0 > f2t

    def assemble(th, L_guess):
        a = Asm(f2t)
        a.label('NEW'); a.call('HICALL'); a.call('WS')
        if extra: a.call('XTRA')
        a.ret()
        a.label('HICALL'); a.emit(b'\xF0\x00'); a.f0_resume(hi, th)          # absolute jump to the high LOD
        a.label('WS'); a.emit(b'\xF0\x00')
        if hide:
            x86(a, eye_cull(*hide, 'NONE', "mov eax, {LOG}\ncall eax") + "push eax\npush {THUNK}\nret",
                dict(LOG=('WLOG', 0), THUNK=(th, 0), NONE=('WNONE', 0)))
        else:
            x86(a, "mov eax, {LOG}\ncall eax\npush eax\npush {THUNK}\nret", dict(LOG=('WLOG', 0), THUNK=(th, 0)))
        wire_far(a, W, zd)
        if extra: a.label('XTRA'); extra(a, th)
        # the thunk is OUTSIDE this block: Asm.addr(int) uses it as is (its final offset after the insert)
        blob, rel = a.link()
        return blob, rel
    blob, _ = assemble(th0, 0)
    L = len(blob) + ((-len(blob)) % 4)
    # grow the VA space first (thunks in CODE are fixed by grow_vas), then patch the grown CODE
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    need = 0x1000 + len(c) + L - nxt
    g = 0 if need <= 0 else (need + 0xFFF) // 0x1000 * 0x1000
    d2 = grow_vas(d, g) if g else d
    pe2, _, secs2 = pe_sections(d2); code2 = secs2[0]
    c2 = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
    blob, rel = assemble(th0 + L, L)
    blob += bytes(L - len(blob))
    struct.pack_into('<h', c2, wr + 22, f2t - (wr + 24))                   # wrapper's 48 -> NEW
    assert -32768 <= f2t - (wr + 24) < 32768
    struct.pack_into('<H', c2, 0x10, struct.unpack_from('<H', c2, 0x10)[0] + L)   # F2 table moves by L
    # WASP header LOD jumps (rel16 at 0x39 low, 0x41 mid, 0x45 high end, 0x61 mid in the F0 alt path): a builder that put
    # its LOD stubs AFTER the F2 table (Tiger's Claw) has them moved by the insert too.  Before this fix TCLAW v1/v2's
    # mid/low LOD jumped into face data (v2: op 7F -> FA crashed entering the mission).
    for at in (0x39, 0x41, 0x45, 0x61):
        t = at + 2 + struct.unpack_from('<h', c2, at)[0]
        if t >= f2t:
            assert -32768 <= t + L - (at + 2) < 32768
            struct.pack_into('<h', c2, at, t + L - (at + 2))
    out = bytes(insert_blocks(bytearray(d2), pe2, secs2, code2, c2, f2t, blob, extra_relocs=[r - f2t for r in rel]))
    # check: every do_start_interp thunk (ff 25 [IAT]) points into .idata
    pe3, _, secs3 = pe_sections(out); cro = secs3[0]['ro']; idv = secs3[1]
    t = th0 + L
    assert out[cro + t:cro + t + 2] == b'\xff\x25', 'thunk moved?'
    iat = struct.unpack_from('<I', out, cro + t + 2)[0]
    assert idv['va'] <= iat < idv['va'] + idv['vs'], hex(iat)
    return out, dict(wrapper=hex(wr), f2=hex(f2t), L=L, grow=g, zd=zd, wires=W, thunk=hex(t))


if __name__ == '__main__':
    args = sys.argv[1:]
    kv = {}
    for k in ('--x0', '--x1'):
        if k in args: i = args.index(k); kv[k] = float(args[i + 1]); del args[i:i + 2]
    ends = None
    if '--ends' in args:                 # --ends "xa,fa,xb,fb;..." (4 wires, 0x12..0x15 order, vu)
        i = args.index('--ends'); spec = args[i + 1]; del args[i:i + 2]
        ends = [((a, b), (c, e)) for a, b, c, e in (map(float, w.split(',')) for w in spec.split(';'))]
        assert len(ends) == 4
    if len(args) != 2: sys.exit(__doc__)
    d = open(args[0], 'rb').read()
    out, info = build(d, kv.get('--x0'), kv.get('--x1'), ends)
    assert len(out) < 65536, len(out)
    open(args[1], 'wb').write(out)
    print(args[1], len(out), info)
