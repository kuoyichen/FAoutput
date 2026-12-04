#!/usr/bin/env python3
"""F-35A underwing stores and pylons (Kuoyi 2026-11-30), same runtime machinery as f18_stores.py: each slot's F0
reads the aircraft's station record in FA's memory and draws the kind that is loaded (or the PT default when no
aircraft object is drawn, e.g. a menu).  A pylon is drawn only while its station holds a weapon type (also after
firing).  Draw order: each pylon and each store is a boxed object handed to f35_order, so the F-35 painter tree
sorts them against the wing, the flaps and each other like the gear legs.

Stations: Kuoyi's ASTOVL.PT (x, up, fwd = weapon centre, mirrored pairs):
    hp6 $7a5 (25, -14, -15) AGM-158   hp7 $5a5 (39, -12, -1) GBU-12D   hp8 $84 (51, -10, -9) AIM-9X
    hp4/hp5 are the internal bays (GBU-29, AIM-120D): not drawn.
Wing: underside up -6 at all three stations; chord at x 25 fwd 13..-23 (flaps x 14..30 hinge at fwd -20),
x 39 fwd 1..-29, x 51 fwd -8..-26.  The outer (AIM-9X) pylon is the short one (Kuoyi).
Space (the file must leave room for the F-35B lift fan and the F-35C wing fold): four shapes only, no AIM-54 (Kuoyi:
'no Phoenix'), no HARM (F35A_24, Kuoyi; AGM-x drawn as AIM-120), no AIM-7 (drawn as AIM-120), no tank (F-35A has
none; F35A_25: drop tanks drawn again, Kuoyi), GBU-3x JDAM drawn as the GBU-12.
Usage: imported by f35a.py (add_stores(d) -> (new file, {('call', stub address): (lo, hi)} boxes in (x, fwd, up)));
every pylon stub and every store stub is its own object in the tree (one box for both let the flap box overlap it).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, '..')):
    if p not in sys.path: sys.path.insert(0, p)
import f18_stores as S
from f18g_growler import faces_bytes, SIG
from sh_subdivide import pe_sections, insert_blocks

NONE, TANK, AIM9, AAM, ARM, LGB, BOMB, AIM7, AIM54, JDAM = range(10)
S.NATIVE = True
KEEP = [TANK, AIM9, AAM, LGB, BOMB]                    # kinds with a shape in this file (F35A_25: tank back, Kuoyi)
DRAW_AS = {AIM7: AAM, AIM54: NONE, JDAM: LGB, ARM: AAM}   # F35A_24 (Kuoyi): no HARM shape, AGM-x as AIM-120
BASE = 480                                             # vertex slots of the store parts (free in the F-35 tree)
UNDER = -6                                             # wing underside
PT = {6: (25, -14, -15), 7: (39, -12, -1), 8: (51, -10, -9)}
DEF = {6: AAM, 7: LGB, 8: AIM9}                        # hp6 AGM-158: drawn as AIM-120 (no HARM shape)
ATT = {st: (x, round(u + S.top_of(DEF[st])), f) for st, (x, u, f) in PT.items()}
ATT[6] = (25, ATT[7][1], -15)   # F35A_26 (Kuoyi: "inner pylon too long, too near the ground"): as short as the middle one
NESTED = {}        # F35C fold: {slot: (x, up, fwd) of the parent frame}: that slot is called from the wing-fold panel
AT = {}            # {slot: (pylon stub, store stub)} (set by add_stores)
TANK_FWD = 10                      # F35A_26 (Kuoyi: "hang the tank further forward"): tank 10 ahead of the slot point
mx = lambda p: (-p[0],) + tuple(p[1:])
SLOTS = {'R6': (6, 2, ATT[6]), 'L6': (6, 1, mx(ATT[6])), 'R7': (7, 2, ATT[7]), 'L7': (7, 1, mx(ATT[7])),
         'R8': (8, 2, ATT[8]), 'L8': (8, 1, mx(ATT[8]))}     # right rank 2: FA fires the right store first
# pylon: (bottom fwd front, rear) on the store top, (top fwd front, rear) inside the wing ahead of the flap hinge
PYL = {6: ((2, -20), (6, -18)), 7: ((5, -15), (-1, -20)), 8: ((-6, -14), (-10, -17))}
PYLONS = {st: S.pylon(UNDER - ATT[st][1], *PYL[st]) for st in PT}    # top on the wing underside: drawn after the
                                                                      # wing from below, so no gap and no poke-through


def shapes():
    return {k: S.SHAPES[k]() for k in KEEP}


def add_stores(d, log=print):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG)
    thunk_old = S.find_thunk(c, tail)
    # C4 reads the model extents in the 3 words before its target: copy the header of the file's own parts
    hc = next(t for t in (i + 16 + struct.unpack_from('<h', c, i + 14)[0] for i in range(len(c) - 16)
                          if c[i] == 0xC4 and c[i + 1] == 0) if 6 <= t < len(c) - 2 and c[t] == 0x82 and c[t + 1] == 0)
    HDR = bytes(c[hc - 6:hc]); assert all(v > 0 for v in struct.unpack('<3h', HDR)), HDR

    def part_bytes(V, F):
        b = bytearray(struct.pack('<BBHH', 0x82, 0, len(V), BASE * 8))
        for v in V: b += struct.pack('<hhh', *v)
        b += faces_bytes(V, F) + b'\x00\x00'
        return HDR + b + b'\x00' * (len(b) % 2)
    SH = shapes()
    parts = {('K', k): part_bytes(*v) for k, v in SH.items()}
    S.SHAPES[LGB](); import fa_weapons; xg, xt = fa_weapons.LAST_GROUPS, fa_weapons.LAST_TOP
    if xg:                                             # GBU: X fins with their own draw order
        V, F = SH[LGB]
        b = struct.pack('<BBHH', 0x82, 0, len(V), BASE * 8) + b''.join(struct.pack('<hhh', *v) for v in V)
        b += fa_weapons.xfin_code(V, F, xg, xt, faces_bytes)
        parts[('K', LGB)] = HDR + b + b'\0' * (len(b) % 2)
    parts.update({('P', st): part_bytes(*v) for st, v in PYLONS.items()})
    assert BASE + max(len(v[0]) for v in list(SH.values()) + list(PYLONS.values())) <= 594, 'store slots reach the gear slots'

    NK = 10
    STUB = 2 + 5 + 5 + 2 * NK
    at, p = {}, tail
    for s in SLOTS:
        at['S' + s] = p; p += STUB
        for k in KEEP: at[('L', s, k)] = p; p += 18
        at['P' + s] = p; p += 2 + 5 + 5 + 4
        at[('LP', s)] = p; p += 18
    at['EMPTY'] = p; p += 2
    at['SUB'] = p
    sub, _ = S.sub_bytes(0, 0); p += len(sub)
    pad = p % 2; p += pad
    for k in parts: at[k] = p + len(HDR); p += len(parts[k])
    L = p - tail
    blk = bytearray()
    for s, (st, rank, ps) in SLOTS.items():
        if s in NESTED: ps = tuple(a - b for a, b in zip(ps, NESTED[s]))
        o = at['S' + s]; assert len(blk) == o - tail
        blk += b'\xf0\x00\x68' + struct.pack('<I', st | rank << 8 | DEF[st] << 16) + b'\xe8' + struct.pack('<i', at['SUB'] - (o + 12))
        for kd in range(NK):
            k = DRAW_AS.get(kd, kd)
            blk += struct.pack('<h', (at[('L', s, k)] if k in KEEP else at['EMPTY']) - (o + 12))
        for k in KEEP:
            q = at[('L', s, k)]
            pk = (ps[0], ps[1], ps[2] + (TANK_FWD if k == TANK else 0))
            blk += struct.pack('<BB6h', 0xC4, 0, *pk, 0, 0, 0) + struct.pack('<h', at[('K', k)] - (q + 16)) + b'\x00\x00'
        o = at['P' + s]; assert len(blk) == o - tail
        blk += b'\xf0\x00\x68' + struct.pack('<I', st | 1 << 8 | 1 << 16 | 1 << 24) + b'\xe8' + struct.pack('<i', at['SUB'] - (o + 12))
        blk += struct.pack('<hh', at['EMPTY'] - (o + 12), at[('LP', s)] - (o + 12))
        q = at[('LP', s)]
        blk += struct.pack('<BB6h', 0xC4, 0, ps[0], ps[1], 0, 0, 0, 0) + struct.pack('<h', at[('P', st)] - (q + 16)) + b'\x00\x00'
    blk += b'\x00\x00'
    assert len(blk) == at['SUB'] - tail
    sub, rel = S.sub_bytes(at['SUB'], thunk_old + L)
    blk += sub + b'\x00' * pad
    for k in parts: blk += parts[k]
    assert len(blk) == L, (len(blk), L)
    log(f'stores: {L} bytes ({sum(len(v) for v in parts.values())} shapes), thunk {thunk_old:#x}')
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), [at['SUB'] - tail + rel])
    # boxes (x, fwd, up): a store = every kind that can hang there; a pylon = its slab
    boxes = {}
    AT.clear(); AT.update({s: (at['P' + s], at['S' + s]) for s in NESTED})
    bx = lambda P: (tuple(min(q[j] for q in P) for j in range(3)), tuple(max(q[j] for q in P) for j in range(3)))
    for s, (st, rank, ps) in SLOTS.items():
        if s in NESTED: continue
        boxes[('call', at['S' + s])] = bx([(ps[0] + x, ps[2] + f + (TANK_FWD if k == TANK else 0), ps[1] + u)
                                           for k, (V, F) in SH.items() for x, f, u in V])
        boxes[('call', at['P' + s])] = bx([(ps[0] + x, f, ps[1] + u) for x, f, u in PYLONS[st][0]])
    return out, boxes
