#!/usr/bin/env python3
"""F-14 glove pylon drawn over the far intake (Kuoyi 2026-12-20, seen in tools/fa_render).

Cause: the main-LOD BSP puts each glove pylon in its side's store group, and the nodes that order "body" against a
store group (0x1092 left, 0x107D right) use a 45-degree plane under the glove.  From low on the OTHER side the eye is
still on the "body first" side of that plane, so the far pylon is painted after the far intake that should hide it.

Fix (only F14.SH; nothing removed, nothing else reordered):
  plane per side through the intake's outer-bottom edge (x +-18, up -12) and the pylon's inner-bottom edge (x +-24, up -2):
      v = 857*(+-x + 18) + 514*(up + 12)      (eye in object units, FA 0x51CDAA / 0x51CDAC)
  v > 0 (and eye below, on the other side: s*x > 0.4*|fwd-15|)  ->  the intake is between the eye and that pylon: draw the pylon BEFORE the body (body paints over it) and
             skip it at its old place in the store group;
  v <= 0 ->  everything exactly as before.
  Node site (0x1092 / 0x107D) -> F0 trampoline -> chooser x86 -> [EARLY: call pylon stub] -> copy of the node (children via
  F0 trampolines) -> trampoline back to node+18.  Old pylon call (12 00 at 0x796A / 0x7964) -> LATE x86: v > 0 -> return,
  else -> pylon stub (0x8126 / 0x8104, the station-6 check + pylon C4).
usage: python3 f14_pylon_order.py IN.SH OUT.SH   (works on F14/F14B/F14J/F14S/F14W/FIR/FBC; stub/call found by signature)
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, insert_blocks

EYE_X, EYE_UP, EYE_FWD = 0x51CDAA, 0x51CDAC, 0x51CDAE
FWD0 = 15
SIDE_NUM, SIDE_DEN = int(os.environ.get('SIDE_NUM', 40)), int(os.environ.get('SIDE_DEN', 1))   # s*x > |fwd-15|*DEN/NUM; F14_27 = 40/1, F14_26 was 5/2
# side: (node, late call site, pylon stub, x sign)
SIDES = {'L': (0x1092, 0x796A, 0x8126, +1), 'R': (0x107D, 0x7964, 0x8104, -1)}
PX, PU, KX, KU = 18, 12, 857, 514
# livery SHs (F14B/J/S/W) keep the BSP nodes but their store stubs sit elsewhere: find stub + call by signature
STUB_SIG = {'L': bytes.fromhex('f0006806010101e86400000062000400'), 'R': bytes.fromhex('f0006806010101e88600000084000400')}


def locate(c):
    out = {}
    for s, (n, site, stub, sign) in SIDES.items():
        st = [i for i in range(len(c)) if c[i:i + 16] == STUB_SIG[s]]
        assert len(st) == 1, (s, st)
        calls = [i for i in range(len(c) - 4) if c[i] == 0x12 and c[i + 1] == 0 and i + 4 + struct.unpack_from('<h', c, i + 2)[0] == st[0]]
        assert len(calls) == 1, (s, calls)
        assert c[n] == 0x06 and c[n + 1] == 0, (s, hex(n))
        out[s] = (n, calls[0], st[0], sign)
    return out


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def find_thunk(c):
    for i in range(len(c) - 13):
        if c[i] == 0xF0 and c[i + 1] == 0 and c[i + 2] == 0x68 and c[i + 7] == 0x68 and c[i + 12] == 0xC3:
            return struct.unpack_from('<I', c, i + 8)[0]
    raise SystemExit('no F0 trampoline found')


def vcode(sign, yes, no):
    """x86 that pushes `yes` (bytecode VA, then the thunk) when the far intake hides this pylon, else `no`:
         s*x > 0.4*|fwd - 15|   (eye on the other side, not ahead of / behind the jet)
         up < 0                 (eye below the glove)
         v > 0                  (eye beyond the plane through intake edge and pylon edge)"""
    x = b'\x0f\xbf\x05' + struct.pack('<I', EYE_X) + (b'\xf7\xd8' if sign < 0 else b'')          # eax = s*x
    x += b'\x0f\xbf\x0d' + struct.pack('<I', EYE_FWD) + b'\x83\xe9' + bytes([FWD0])             # ecx = fwd - 15
    x += b'\x89\xca\xc1\xfa\x1f\x31\xd1\x29\xd1'                                            # ecx = |ecx|
    x += b'\x6b\xc0' + bytes([SIDE_NUM]) + b'\x6b\xc9' + bytes([SIDE_DEN]) + b'\x39\xc8'          # NUM*s*x vs DEN*|fwd-15|
    j1 = len(x); x += b'\x7e\x00'
    x += b'\x0f\xbf\x0d' + struct.pack('<I', EYE_UP) + b'\x85\xc9'                             # up < 0
    j2 = len(x); x += b'\x7d\x00'
    x += b'\x0f\xbf\x05' + struct.pack('<I', EYE_X)
    x += (b'\x83\xc0' if sign > 0 else b'\x83\xe8') + bytes([PX])          # x + 18  /  x - 18
    x += b'\x69\xc0' + struct.pack('<i', KX * sign)                        # * (+-857)
    x += b'\x83\xc1' + bytes([PU]) + b'\x69\xc9' + struct.pack('<i', KU) + b'\x01\xc8\x85\xc0'
    j3 = len(x); x += b'\x7e\x00'
    x += b'\x68' + struct.pack('<I', yes) + b'\x68' + struct.pack('<I', THUNK[0]) + b'\xc3'
    no_at = len(x)
    x += b'\x68' + struct.pack('<I', no) + b'\x68' + struct.pack('<I', THUNK[0]) + b'\xc3'
    x = bytearray(x)
    for j in (j1, j2, j3): x[j + 1] = no_at - (j + 2)
    return bytes(x)


THUNK = [0]


def side_block(c, va, base, thunk, n, site, stub, sign):
    """returns block bytes, relocs (offsets in block), node trampoline (written over the node after insertion)"""
    assert c[n] == 0x06 and c[n + 1] == 0, hex(n)
    assert c[site] == 0x12 and c[site + 1] == 0 and site + 4 + struct.unpack_from('<h', c, site + 2)[0] == stub, hex(site)
    A = n + 16 + struct.unpack_from('<h', c, n + 14)[0]; B = n + 18 + struct.unpack_from('<h', c, n + 16)[0]
    tr = lambda tgt: b'\xf0\x00\x68' + struct.pack('<I', tgt) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
    TA, TB, TP = 0, 13, 26
    EARLY = 39; NODE = EARLY + 4; BACK = NODE + 18; RET = BACK + 13; LATE = RET + 2
    THUNK[0] = thunk
    XL = vcode(sign, va + base + RET, va + stub)
    CHO = LATE + 2 + len(XL)
    XC = vcode(sign, va + base + EARLY, va + base + NODE)
    blk = bytearray()
    blk += tr(va + A) + tr(va + B) + tr(va + stub)
    blk += b'\x12\x00' + struct.pack('<h', TP - (EARLY + 4))
    blk += bytes(c[n:n + 14]) + struct.pack('<hh', TA - (NODE + 16), TB - (NODE + 18))
    blk += tr(va + n + 18)
    blk += b'\x00\x00'
    blk += b'\xf0\x00' + XL                         # LATE
    assert len(blk) == CHO
    blk += b'\xf0\x00' + XC                         # chooser
    rl = [TA + 3, TA + 8, TB + 3, TB + 8, TP + 3, TP + 8, BACK + 3, BACK + 8]
    for e in (CHO, len(blk)):
        rl += [e - 22 + 1, e - 22 + 6, e - 11 + 1, e - 11 + 6]
    site_tr = (n, b'\xf0\x00\x68' + struct.pack('<I', va + base + CHO) + b'\x68' + struct.pack('<I', thunk) + b'\xc3')
    late = (site, base + LATE)
    return bytes(blk), rl, site_tr, late


def make(d):
    pe, secs, code, c = code_of(d)
    va = code['va']; tail = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])); assert tail > 0
    thunk0 = find_thunk(c)
    sides = locate(c)
    # pass 1: sizes
    L = sum(len(side_block(c, va, 0, 0, *sides[s])[0]) for s in sides)
    thunk = thunk0 + L                       # the thunks after the signature move by L
    blocks = bytearray(); relocs = []; sites = []; lates = []
    for s in ('L', 'R'):
        blk, rl, st, lt = side_block(c, va, tail + len(blocks), thunk, *sides[s])
        relocs += [len(blocks) + r for r in rl]; sites.append(st); lates.append(lt); blocks += blk
    assert len(blocks) == L
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blocks), extra_relocs=relocs,
                                  extra_abs=[n + k for n, _ in sites for k in (3, 8)]))
    for n, t in sites:
        out[code['ro'] + n:code['ro'] + n + len(t)] = t
    for site, tgt in lates:
        rel = tgt - (site + 4); assert -32768 <= rel < 32768, rel
        struct.pack_into('<h', out, code['ro'] + site + 2, rel)
    _, _, s2 = pe_sections(out)
    cs = next(s for s in s2 if s['name'] == 'CODE')
    assert cs['va'] + cs['vs'] <= min(s['va'] for s in s2 if s['va'] > cs['va']), 'CODE runs into the next section'
    assert len(out) < 65536, len(out)
    return bytes(out)


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out = make(open(src, 'rb').read())
    open(dst, 'wb').write(out); print('wrote', dst, len(out))
