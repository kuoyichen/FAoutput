#!/usr/bin/env python3
"""B-17G gun barrels as thin black lines (Kuoyi 2026-12-10: "機槍的黑線（細細的，如同F-14 尾勾）不用立體形狀").

One `BC col` + `96 00 a*8 b*8` line per barrel (the F-14 tail-hook line op), at the 9 gun hardpoints of
B17_14.PT (b17_pt_arm.cjs), pointing along each hardpoint's slew centre (slewH + = toward +x, slewP + = up).
Twin mounts (chin, top, ball, tail) get two parallel lines.

Lines are drawn around the whole main LOD: the main root's wrapper (b17_bay TR0 F0 goto -> WRAP) is redirected to a
chain of 06 plane nodes, one per gun, plane = the local skin tangent through the mount, outward normal:
eye outside -> body, then the line on top; eye inside -> line first, the body covers it.  The last node's body
branch is a goto to the old WRAP.  Vertices: one 82 load (slots 730..) ahead of the chain.
Usage: python3 b17_guns.py in.SH out.SH
"""
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
STOCK_F0 = 0x134d
ROOT = 0x9bc                          # main LOD root `12 -> TR0` (b17_bay)
SLOT = 730
COL = 0xA0                            # black (prop blades use it too)
LEN = 9                               # barrel length (units, 10 u/m)
# (name, mount (x, up, fwd), slewH deg, slewP deg, twin, outward normal (x, up, fwd))
GUNS = [('chin', (0, -10, 53), 0, -20, True, (0, -1, 0.4)),
        ('cheekL', (-10, 2, 42), -30, 0, False, (-1, 0, 0)),
        ('cheekR', (10, 2, 42), 30, 0, False, (1, 0, 0)),
        ('top', (0, 19, 14), 0, 30, True, (0, 1, 0)),
        ('radio', (0, 16, -45), 180, 30, False, (0, 1, 0)),
        ('ball', (0, -14, -58), 0, -45, True, (0, -1, 0)),
        ('waistL', (-11, 4, -80), -90, 0, False, (-1, 0, 0)),
        ('waistR', (11, 4, -80), 90, 0, False, (1, 0, 0)),
        ('tail', (0, 3, -158), 180, 0, True, (0, 0, -1))]


def lines():
    V, L = [], []
    for name, m, h, p, twin, n in GUNS:
        hr, pr = math.radians(h), math.radians(p)
        dv = (math.sin(hr) * math.cos(pr), math.sin(pr), math.cos(hr) * math.cos(pr))     # x, up, fwd
        side = (math.cos(hr), 0, -math.sin(hr))                                           # horizontal, across
        offs = (-1, 1) if twin else (0,)
        ll = []
        for o in offs:
            a = tuple(m[j] + o * side[j] for j in range(3))
            b = tuple(a[j] + LEN * dv[j] for j in range(3))
            ll.append((len(V), len(V) + 1)); V += [a, b]
        L.append(ll)
    return V, L


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    thunk_va = struct.unpack_from('<I', c, STOCK_F0 + 0x12)[0]
    assert c[ROOT] == 0x12
    TR0 = ROOT + 4 + struct.unpack_from('<h', c, ROOT + 2)[0]
    assert c[TR0:TR0 + 3] == b'\xf0\x00\x68' and c[TR0 + 7] == 0x68 and c[TR0 + 12] == 0xC3, hex(TR0)
    old_wrap = struct.unpack_from('<I', c, TR0 + 3)[0]
    assert 0x1000 <= old_wrap < 0x1000 + tail
    V, L = lines()
    base_va = 0x1000 + tail
    # layout: [82 load] [node_0 .. node_8, each followed by 1E] [LINE_k: BC 96.. 1E] [GOTO old wrap]
    blk = bytearray(); relocs = []
    blk += b'\x82\x00' + struct.pack('<HH', len(V), SLOT * 8) + b''.join(
        struct.pack('<3h', *[int(round(v[j])) for j in (0, 2, 1)]) for v in V)       # 82 order: x, fwd, up
    # pass 1 sizes: node 18 + 1E = 19 each
    n0 = len(blk); nn = len(GUNS)
    lines_at = n0 + 19 * nn
    lsz = [sum(2 + 6 for _ in ll) + 1 for ll in L]
    line_off = [lines_at + sum(lsz[:k]) for k in range(nn)]
    goto_off = lines_at + sum(lsz)
    node_off = [n0 + 19 * k for k in range(nn)]
    for k, (name, m, h, p, twin, n) in enumerate(GUNS):
        Ln = math.sqrt(sum(t * t for t in n)); nv = [int(round(t * 32000 / Ln)) for t in n]
        dd = [-m[0], -m[1], -m[2]]
        po = len(blk); assert po == node_off[k]
        A = node_off[k + 1] if k + 1 < nn else goto_off           # rest of the model
        B = line_off[k]
        blk += struct.pack('<BB6h', 0x06, 0, nv[0], dd[0], nv[1], dd[1], nv[2], dd[2])
        blk += struct.pack('<hh', A - (po + 16), B - (po + 18)) + b'\x1e'
    for k, ll in enumerate(L):
        assert len(blk) == line_off[k]
        for a, b in ll: blk += bytes([0xBC, COL]) + struct.pack('<BBHH', 0x96, 0, (SLOT + a) * 8, (SLOT + b) * 8)
        blk += b'\x1e'
    assert len(blk) == goto_off
    blk += b'\xf0\x00\x68'; relocs.append(len(blk)); blk += struct.pack('<I', old_wrap)
    blk += b'\x68'; relocs.append(len(blk)); blk += struct.pack('<I', thunk_va + 0) + b'\xc3'
    struct.pack_into('<I', blk, relocs[1], thunk_va + len(blk))
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - len(c)
    if len(blk) > room:
        grow = (len(blk) - room + 0xFFF) & ~0xFFF
        d = grow_vas(d, grow); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
        c2 = bytearray(d[code['ro']:code['ro'] + code['vs']]); c2[:tail] = c[:tail]; c = c2
        print('grew VA by', hex(grow))
    o = bytearray(insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs))
    # TR0's pushed VA already has a relocation entry; write the new target after the insert (not shifted)
    pe2, _, secs2 = pe_sections(o); code2 = next(s for s in secs2 if s['name'] == 'CODE')
    assert struct.unpack_from('<I', o, code2['ro'] + TR0 + 3)[0] == old_wrap
    struct.pack_into('<I', o, code2['ro'] + TR0 + 3, base_va)
    assert len(o) < 65536, len(o)
    open(dst, 'wb').write(o)
    print('gun lines', sum(len(ll) for ll in L), 'block', len(blk), 'slots', SLOT, '..', SLOT + len(V) - 1, 'wrote', dst, len(o))


if __name__ == '__main__':
    main()
