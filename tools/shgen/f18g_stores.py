"""F18G-only additions to f18_stores.py (Kuoyi 2026-12-02: keep the Growler code apart from the F18/C/D/E/F code).
f18_stores.build() imports this module only when f18_stores.SPIN or UNIT_GROUPS is set (f18g_pods.py does):
  * SPIN: a fixed pod whose nose propeller turns while the jet moves (F0 stub: x86 sets the prop C4 roll)
  * UNIT_GROUPS: several units drawn by one hand-made sub-tree of 06 plane nodes, placed as one unit
"""
import struct
from f18_stores import asm


SPIN_RATE = 197                    # prop roll units (65536 = 1 turn) per ms: 3 turns a second
SPIN_STOP = 256                    # |speed| below this (ft/s x 256) = stopped: prop held at roll 0


def spin_x86(disp):
    """Roll word at [nx + disp] (nx = the label after `call`) = time * SPIN_RATE while the drawn jet moves, else 0."""
    return f"""
        pushfd
        pushad
        call nx
    nx:
        pop ebx
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        xor eax, eax
        test esi, esi
        jz put
        mov edx, dword ptr [esi + 0x34]
        add edx, {SPIN_STOP - 1}
        cmp edx, {2 * SPIN_STOP - 2}
        jbe put
        call dword ptr [0x593758]
        imul eax, eax, {SPIN_RATE}
    put:
        mov word ptr [ebx + {disp}], ax
        popad
        popfd
    """


def tree_size(tr):
    if tr[0] == 'node': return 20 + tree_size(tr[3]) + tree_size(tr[4])
    return sum(16 if it[0] == 'c4' else 4 for it in tr[1]) + 2


def tree_bytes(tr, o, at):
    if tr[0] == 'node':
        _, n, d, A, B = tr
        a = o + 20; b = a + tree_size(A)
        out = struct.pack('<BB6h', 0x06, 0, n[0], d[0], n[1], d[1], n[2], d[2]) + struct.pack('<hh', a - (o+16), b - (o+18)) + b'\x00\x00'
        return out + tree_bytes(A, a, at) + tree_bytes(B, b, at)
    out = b''
    for it in tr[1]:
        q = o + len(out)
        if it[0] == 'c4': out += struct.pack('<BB6h', 0xC4, 0, *it[2], 0, 0, 0) + struct.pack('<h', at[it[1]] - (q+16))
        else: out += b'\x12\x00' + struct.pack('<h', at['S' + it[1]] - (q+4))
    return out + b'\x00\x00'


def spin_stub(o, va, thunk_va, body_at, body_ps, prop_at, prop_ps):
    """F0 stub at CODE offset o: x86 sets the prop roll, then the interpreter runs the list after it: a plane node
    at the prop disc (eye ahead -> body then prop, else prop then body), body C4, prop C4.  Returns bytes and the
    offsets (from o) of its two absolute pushes."""
    ln = len(asm(spin_x86(100)))
    stub_len = 2 + ln + 11
    L = o + stub_len                                   # list
    A, B = L + 20, L + 38
    nx = o + 2 + 7
    x = asm(spin_x86(B + 12 - nx)); assert len(x) == ln
    b = b'\xf0\x00' + x + b'\x68' + struct.pack('<I', va(L)) + b'\x68' + struct.pack('<I', thunk_va) + b'\xc3'
    pf = prop_ps[2]
    b += struct.pack('<BB6h', 0x06, 0, 0, 0, 0, 0, 16384, -pf) + struct.pack('<hh', A - (L+16), B - (L+18)) + b'\x00\x00'
    b += struct.pack('<BB6h', 0xC4, 0, *body_ps, 0, 0, 0) + struct.pack('<h', body_at - (A+16)) + b'\x00\x00'
    b += struct.pack('<BB6h', 0xC4, 0, *prop_ps, 0, 0, 0) + struct.pack('<h', prop_at - (B+16)) + b'\x00\x00'
    assert len(b) == stub_len + 56
    return b, [2 + ln + 1, 2 + ln + 6]




def spin_len():
    """bytes of one spin stub with its list"""
    return 2 + len(asm(spin_x86(100))) + 11 + 56
