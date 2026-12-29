#!/usr/bin/env python3
"""F-16 variants by vertex moves only (Kuoyi 2026-12-29): two-seat canopy (D), dorsal avionics spine (S), conformal
fuel tanks (C).  No faces are added here (the two-seat cockpit interior is f16_twoseat.py), so the BSP stays the
stock one and the file size does not change.  Points are matched by coordinate (x mirrored), LOD 0 main buffer.
usage: f16_var.py V.json MAP.json FLAGS     (FLAGS: any of D S C, e.g. DS)"""
import json, os, sys
CFT_LOW = tuple(int(x) for x in os.environ.get('CFT_LOW', '6,5,3').split(','))
CFT_HIGH = tuple(int(x) for x in os.environ.get('CFT_HIGH', '6,5,3').split(','))

def moves(flags):
    """[stage dict {old point: new point}], applied one after the other (S works on the D-moved points)"""
    stages = []; M = {}
    LEFT = {(5, -21, 7): (-4, -21, 7), (9, 20, 3): (-10, 20, 3), (7, -21, 2): (-8, -21, 2)}   # the stock mesh is not
    def mv(src, dst):                                                                            # quite symmetric
        for s in (1, -1):
            a = LEFT.get(tuple(src), (-src[0], src[1], src[2])) if s < 0 else tuple(src)
            M[a] = (s * dst[0], dst[1], dst[2])
    def stage():
        nonlocal M
        if M: stages.append(M)
        M = {}
    if 'D' in flags:
        # F-16B brochure line drawing (ref F16A_F16B_line.png): the canopy runs ~13-15 units farther aft, rear seat
        # 14 behind the front one; the dorsal top behind the canopy moves aft with it
        mv((0, 43, 12), (0, 30, 12)); mv((2, 43, 10), (2, 30, 10))        # glass ring over the (new) rear seat
        mv((3, 42, 7), (3, 29, 7)); mv((0, 42, 7), (0, 29, 7))            # sill / floor rear corners
        mv((0, 28, 10), (0, 15, 10))                                      # glass rear tip
        mv((3, 28, 9), (3, 15, 9))
        mv((0, 20, 9), (0, 8, 9)); mv((3, 20, 9), (3, 8, 9))
    if 'S' in flags:
        # dorsal avionics spine (two-seat Block 50/52+, F-16I): the top behind the canopy is raised to the canopy's
        # rear end and runs level back to the fin fillet; x 0 / 3 / 5 edges kept level so the long strips stay flat
        assert 'D' in flags; stage()
        for a, b in (((0, 15, 10), (0, 15, 11)), ((3, 15, 9), (3, 15, 10)), ((0, 8, 9), (0, 8, 11)), ((3, 8, 9), (3, 8, 10)),
                     ((5, 20, 8), (5, 20, 9)), ((0, -21, 8), (0, -21, 11)), ((3, -21, 8), (3, -21, 10)), ((5, -21, 7), (5, -21, 9)),
                     ((0, -9, 8), (0, -9, 11)),          # front of the fin fillet ridge lies on the top surface
                     ((1, -27, 8), (1, -27, 10))):       # fillet foot at the fin leading edge: onto the spine's back slope
            mv(a, b)
    if 'C' in flags:
        stage()
        # conformal fuel tanks on the upper fuselage shoulders, from behind the canopy to the wing trailing edge:
        # the shoulder points of rings 20 / -21 go up and out in pairs (same new x, up) so the long strips stay flat,
        # rings 28 / -48 rise a little (front / rear taper); points at x >= 11 (wing root, strake) stay
        hA, hB, hC = CFT_HIGH if 'S' in flags else CFT_LOW    # without the spine the tanks stay under the dorsal line
        for a, b in (((7, 20, 6), (8, 20, hA)), ((6, -21, 5), (8, -21, hA)), ((8, 20, 4), (9, 20, hB)), ((7, -21, 3), (9, -21, hB)),
                     ((9, 20, 3), (10, 20, hC)), ((7, -21, 2), (10, -21, hC)),
                     ((6, 28, 6), (6, 28, 7)), ((8, 28, 4), (8, 28, 5)), ((6, -48, 4), (6, -48, 5))):
            mv(a, b)
    stage()
    return stages

def moves1(flags):
    """LOD 1 (medium distance, coarse: black canopy triangles, one spine ridge)"""
    M = {}
    def mv(a, b):
        M[a] = b; M[(-a[0], a[1], a[2])] = (-b[0], b[1], b[2])
    if 'D' in flags:
        mv((1, 30, 9), (1, 18, 9)); mv((0, 28, 9), (0, 16, 9)); mv((1, 26, 10), (1, 14, 10 + ('S' in flags)))
        mv((6, 26, 5), (6, 16, 5))
    if 'S' in flags:
        mv((1, -10, 9), (1, -10, 11))
    return M


def main():
    J = json.load(open(sys.argv[1])); flags = sys.argv[3]
    B = {b['id']: b for b in J['bufs']}
    out = {}
    for M in moves(flags):
        hit = set()
        for v in J['verts']:
            b = B[v['buf']]
            if b['lod'] != 0 or b['sub']: continue
            k = tuple(out.get(v['id'], v['p']))
            if k in M: out[v['id']] = list(M[k]); hit.add(k)
        miss = set(M) - hit
        assert not miss, miss
    M = moves1(flags); hit = set()
    for v in J['verts']:
        if B[v['buf']]['lod'] != 1: continue
        k = tuple(v['p'])
        if k in M: out[v['id']] = list(M[k]); hit.add(k)
    print('LOD 1 not found:', set(M) - hit)
    json.dump(out, open(sys.argv[2], 'w')); print(len(out), 'vertices moved')

if __name__ == '__main__': main()
