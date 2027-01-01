"""Hang extra convex units (82 + F6 + faces + 1E) around the LOD-0 BSP root, each under its own 06 plane:
eye on the + side of the plane -> rest of the model first, then the unit; eye on the - side -> unit first.
Works on a plain root node (06 / 6C / 0C...) and on a root that an earlier wrap already turned into `6E call`.
wrap(c, tail, units) -> (cc, blk): cc = patched CODE, blk = bytes to insert at the CODE signature (insert_blocks).
units = [(unit_bytes, n, d)] with n, d = (x, up, fwd) shorts: value = sum n_j * (eye_j + d_j), n scaled to 16384."""
import struct, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SG = os.path.dirname(HERE)
for p in (SG, os.path.join(SG, 'f16')): sys.path.insert(0, p)
from f16_canard import find_root


def plane(normal, point):
    """normal (x, up, fwd) any length, point (x, up, fwd) on the plane -> (n, d)"""
    L = sum(v * v for v in normal) ** 0.5
    return [int(round(16384 * v / L)) for v in normal], [int(round(-v)) for v in point]


def wrap(c, tail, units):
    p = find_root(c); op = c[p]
    blk = bytearray(); starts = []
    for ub, n, d in units:
        starts.append(len(blk)); blk += ub
    if op == 0x6E:                                    # already wrapped: chain in front of the old call target
        old = p + 6 + struct.unpack_from('<i', c, p + 2)[0]
        rest = len(blk); blk += b'\x6e\x00' + struct.pack('<i', old - (tail + rest + 6)) + b'\x1e'
    else:
        NL, fA, fB = {0x06: (18, 14, 16), 0x6C: (10, 6, 8)}.get(op, (14, 10, 12))
        tA = p + fA + 2 + struct.unpack_from('<h', c, p + fA)[0]
        tB = p + fB + 2 + struct.unpack_from('<h', c, p + fB)[0]
        rest = len(blk); TRa = rest + NL + 1; TRb = TRa + 7
        cp = bytearray(c[p:p + NL])
        struct.pack_into('<h', cp, fA, TRa - (rest + fA + 2)); struct.pack_into('<h', cp, fB, TRb - (rest + fB + 2))
        blk += cp + b'\x1e'
        blk += b'\x6e\x00' + struct.pack('<i', tA - (tail + TRa + 6)) + b'\x1e'
        blk += b'\x6e\x00' + struct.pack('<i', tB - (tail + TRb + 6)) + b'\x1e'
    # nodes, innermost first: node_i: A -> previous (rest), B -> unit_i
    prev = rest
    for (ub, n, d), hs in zip(units, starts):
        NN = len(blk)
        blk += struct.pack('<BB6h', 0x06, 0, n[0], d[0], n[1], d[1], n[2], d[2])
        blk += struct.pack('<hh', prev - (NN + 16), hs - (NN + 18)) + b'\x1e'
        prev = NN
    cc = bytearray(c)
    if op == 0x6E:
        struct.pack_into('<i', cc, p + 2, (tail + prev) - (p + 6))
    else:
        pat = b'\x6e\x00' + struct.pack('<i', (tail + prev) - (p + 6)) + b'\x38' + struct.pack('<h', NL - 9)
        cc[p:p + NL] = pat + b'\x00' * (NL - len(pat))
    return cc, blk
