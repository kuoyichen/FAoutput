"""MK-83 store fuze quad fix (Kuoyi 2026-12-29, F16CC external-view crash dumps 17244 / 18004).

The MK-83 store shape (Kuoyi's MK83.SH through f18_stores _W('MK83.SH', 28)) starts with a 4-corner fuze face
(-1,8,-3) (0,8,-4) (0,10,-3) (0,9,-3) whose last corner is only 0.45 units off its neighbours' line: FA's flat filler
0x4C6ECC can crash on it.  This patches an existing SH without rebuilding it:

  split (default): the face is drawn as two triangles in a block before the CODE signature (sh_crashfix.fix style:
         `38` out, triangles, `38` back).  Needs ~50 B under the 65,024 B file limit.
  drop:  for full files.  The face becomes the triangle of its first three corners (the 0.45-unit sliver goes) and
         the rest of its part moves up 2 bytes (the part is plain faces ending in 00 00; no jumps or relocations
         inside it are allowed, checked).

usage: python3 fuze_fix.py IN.SH OUT.SH [split|drop]
"""
import struct, sys
import numpy as np
import sh_crashfix as C
from sh_subdivide import pe_sections, parse_face, insert_blocks
from f14_nose import face_bytes

FUZE = [(-1, 8, -3), (0, 8, -4), (0, 10, -3), (0, 9, -3)]


def find(c):
    out = []
    o = 0
    while True:
        o = c.find(b'\x82\x00', o)
        if o < 0: return out
        if o + 6 <= len(c):
            n, t = struct.unpack_from('<HH', c, o + 2); e = o + 6 + 6 * n
            if 4 <= n <= 200 and t % 8 == 0 and e < len(c) and c[e] == 0xFC:
                V = [struct.unpack_from('<3h', c, o + 6 + 6 * k) for k in range(n)]
                f = parse_face(c, e)
                if f and f['n'] == 4 and [i - t // 8 for i in f['idx']] == [0, 1, 2, 3] and V[:4] == FUZE \
                        and not f['fl'] & 4:
                    out.append((e, f, np.array(V[:4], float), o, n, t))
        o += 1


def part_end(c, p):
    """walk plain faces / F6 from p to the part's 00 00; None if anything else is in the way"""
    while p < len(c) - 1:
        if c[p] == 0 and c[p + 1] == 0: return p
        if c[p] == 0xF6: p += 7; continue
        f = parse_face(c, p)
        if not f: return None
        p = f['end']
    return None


def main():
    a = sys.argv[1:]; mode = a[2] if len(a) > 2 else 'split'
    d = bytearray(open(a[0], 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    todo = find(bytes(c))
    print(f'{a[0]}: {len(todo)} MK-83 fuze face(s) at', [hex(p) for p, *_ in todo])
    if not todo: sys.exit('nothing to do')
    if mode == 'drop':
        for p, f, V, o, n, t in sorted(todo, reverse=True):
            end = part_end(c, f['end']); assert end is not None, 'part is not plain faces'
            new = face_bytes(f['fl'], f['col'], f['idx'][:3], [tuple(v) for v in V[:3]])
            assert len(new) == f['end'] - p - 2, (len(new), f['end'] - p)
            body = bytes(c[f['end']:end + 2])                     # rest of the part + its 00 00
            c[p:end + 2] = new + body + b'\x00\x00'                # 2 spare bytes after the terminator
            assert len(c) == code['vs']
        d[code['ro']:code['ro'] + code['vs']] = c
        out = bytes(d)
    else:
        nxt = min(s['va'] for s in secs if s['va'] > code['va'])
        if nxt - code['va'] - code['vs'] < 256:             # move the later sections first, then read CODE again
            from f18g_growler import grow_vas
            d = bytearray(grow_vas(bytes(d), 0x1000)); pe, opt, secs = pe_sections(d)
            code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
            c = bytearray(d[code['ro']:code['ro'] + code['vs']]); todo = find(bytes(c))
        tail = bytes(c).find(C.SIG); blob = bytearray()
        for p, f, V, o, n, t in todo:
            at = tail + len(blob)
            for tri in ((0, 1, 2), (0, 2, 3)):
                blob += b'\xfc' + f['head'] + b'\x03' + b''.join(struct.pack('<H', f['idx'][i]) for i in tri)
            j = tail + len(blob); back = f['end'] - (j + 3)
            assert -32768 <= back < 32768
            blob += b'\x38' + struct.pack('<h', back)
            go = at - (p + 3); assert -32768 <= go < 32768
            c[p:p + 3] = b'\x38' + struct.pack('<h', go)
        while len(blob) % 2: blob += b'\x1e'
        assert len(blob) < nxt - code['va'] - len(c), 'CODE room'
        out = insert_blocks(d, pe, secs, code, c, tail, bytes(blob))
    if len(out) > C.MAX_FILE: sys.exit(f'too big: {len(out)}')
    open(a[1], 'wb').write(out); print(f'{a[1]}: {mode}, {len(out)} B')


if __name__ == '__main__':
    main()
