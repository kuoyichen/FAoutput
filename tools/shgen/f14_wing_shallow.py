#!/usr/bin/env python3
DEAD (2026-12-20): F14_29 built with this tool hung FA when switching to the external view. Use f14_wing_below.py.
"""F-14 swept wing root drawn over the glove / pylon from slightly below (Kuoyi 2026-12-20, in game, wings swept).

The glove chooser (f14_glove_order.py, nodes 0x1011 left wing / 0x105d right wing) draws
  BELOW (wing, then body)            when eye.up < -|eye.x|/2  (about 27 degrees below or more)
  ABOVE / original node (body, wing) otherwise.
From 5-25 degrees below the NEAR swept wing is therefore painted after the body, and its root (which sits inside
the glove) covers the glove underside, the intake wall and the glove pylon.

Fix: every push of the original NODE in both choosers goes to a new F0 block instead, which picks SHALLOW when
    8*eye.up + |eye.x| < 0      (more than about 7 degrees below)
    _PLswingWing >= SW_MIN      (wings swept back; spread wings keep the old order)
    the eye is on that wing's side (near wing; the far wing keeps the old order)
  SHALLOW = wing group, then body group (body, pylon, AIM-9 cover the root), and on the right side the right glove
  AIM-54 is drawn once more at the end: the factory tree keeps it in the right-wing group, so the body would
  otherwise cover it.  (The left AIM-54 is in the body group already.)
Nothing is removed; every other view keeps its order.
usage: python3 f14_wing_shallow.py IN.SH OUT.SH        (env SW_MIN, default 16384)
"""
import struct, sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, insert_blocks

EYE_X, EYE_UP = 0x51CDAA, 0x51CDAC
SW_MIN = int(os.environ.get('SW_MIN', 16384))
NODES = {'L': 0x1011, 'R': 0x105D}
AIM54R_SIG = bytes.fromhex('f0006807020200e848010000460114 00'.replace(' ', ''))


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def swing_addr(path):
    js = ("const fs=require('fs');const T=%r;function L(f,r){const m={exports:{}};new Function('module','exports','require','self',"
          "fs.readFileSync(T+f,'utf8'))(m,m.exports,r||(x=>{throw new Error(x)}),undefined);return m.exports}"
          "const X=L('sh_x86.js'),F=L('sh_flow.js',()=>X);const R=F.run(fs.readFileSync(process.argv[1]),{obj:false});"
          "console.log(JSON.stringify(R.imp))") % (os.path.join(HERE, '..', ''),)
    return json.loads(subprocess.check_output(['node', '-e', js, path]))['_PLswingWing']


def make(d, sw_va):
    pe, secs, code, c = code_of(d)
    va = code['va']
    tail = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])); assert tail > 0
    S = {}
    sites = []
    for n in range(0x1000, 0x1100):     # glove chooser trampolines (left node first, then right; 0x1011 / 0x1058 in F14.SH)
        if c[n] == 0xF0 and c[n + 1] == 0 and c[n + 2] == 0x68 and c[n + 7] == 0x68 and c[n + 12] == 0xC3:
            t = struct.unpack_from('<I', c, n + 3)[0] - va - 79
            if 0 < t < len(c) - 100 and c[t] == 0xF0 and c[t + 26] == 0x06 and c[t + 44] == 0xF0: sites.append(n)
    assert len(sites) == 2, [hex(x) for x in sites]
    for s, n in zip('LR', sites):
        cho = struct.unpack_from('<I', c, n + 3)[0] - va; thunk = struct.unpack_from('<I', c, n + 8)[0]
        at = cho - 79
        assert c[at] == 0xF0 and c[at + 13] == 0xF0 and c[at + 26] == 0x06 and c[at + 44] == 0xF0 and c[cho] == 0xF0, (s, hex(at))
        node_va = va + at + 26
        pat = b'\x68' + struct.pack('<I', node_va) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
        pushes = [i for i in range(cho, cho + 140) if c[i:i + 11] == pat]
        assert 1 <= len(pushes) <= 2, (s, pushes)
        S[s] = dict(at=at, TA=at, TB=at + 13, BACK=at + 44, NODE=at + 26, pushes=pushes, thunk=thunk)
    assert S['L']['thunk'] == S['R']['thunk']
    aim = [i for i in range(len(c)) if c[i:i + 16] == AIM54R_SIG]; assert len(aim) == 1, aim
    aim = aim[0]

    def seqs(base):
        b = bytearray()
        def rel12(tgt): p = base + len(b); b.extend(b'\x12\x00' + struct.pack('<h', tgt - (p + 4)))
        def jmp38(tgt): p = base + len(b); b.extend(b'\x38' + struct.pack('<h', tgt - (p + 3)))
        SEQ_L = base + len(b); rel12(S['L']['TB']); rel12(S['L']['TA']); jmp38(S['L']['BACK'])
        SEQ_R = base + len(b); rel12(S['R']['TB']); rel12(S['R']['TA']); rel12(aim); jmp38(S['R']['BACK'])
        return bytes(b), SEQ_L, SEQ_R

    def build(base, thunk_off, sw_off, hole):
        if hole is None:
            b, SEQ_L, SEQ_R = seqs(base); b = bytearray(b)
        else:
            b = bytearray(); SEQ_L, SEQ_R = hole[1], hole[2]
        # bl = which side's eye.x sign (edx after cdq) means "near wing": left 0xFF (x < 0), right 0
        ENTRY_L = base + len(b); b.extend(b'\xf0\x00\xb3\xff\xeb\x04')
        ENTRY_R = base + len(b); b.extend(b'\xf0\x00\xb3\x00')
        # position independent (the .reloc section is full): esi = address of the pop, targets = esi + disp32
        x = bytearray(); fix = {}; X0 = base + len(b)
        x += b'\xe8\x00\x00\x00\x00\x5e'; POP = X0 + 5
        def disp(tgt_off): return struct.pack('<i', tgt_off - POP)
        def jcc(op, name): fix.setdefault(name, []).append(len(x)); x.extend(bytes([op, 0]))
        x += b'\x0f\xbf\x0d' + struct.pack('<I', EYE_UP) + b'\x0f\xbf\x05' + struct.pack('<I', EYE_X)
        x += b'\x99\x31\xd0\x29\xd0\x8d\x04\xc8\x85\xc0'; jcc(0x7d, 'FAIL')       # 8*up + |x| >= 0 -> old
        x += b'\x66\x81\xbe' + disp(sw_off) + struct.pack('<h', SW_MIN); jcc(0x7c, 'FAIL')  # swing < SW_MIN -> old
        x += b'\x38\xd3'; jcc(0x75, 'FAIL')                                                # far wing -> old
        x += b'\x8d\x86' + disp(SEQ_R) + b'\x84\xdb'; jcc(0x74, 'RET')
        x += b'\x8d\x86' + disp(SEQ_L); jcc(0xeb, 'RET')
        lab = {'FAIL': len(x)}
        x += b'\x8d\x86' + disp(S['R']['NODE']) + b'\x84\xdb'; jcc(0x74, 'RET')
        x += b'\x8d\x86' + disp(S['L']['NODE'])
        lab['RET'] = len(x); x += b'\x50\x8d\x86' + disp(thunk_off) + b'\x50\xc3'
        for name, L_ in fix.items():
            for j in L_:
                r = lab[name] - (j + 2); assert -128 <= r < 128, (name, r); x[j + 1] = r & 255
        b.extend(x)
        return bytes(b), [], ENTRY_L, ENTRY_R

    # free CODE room (65,024 B file limit); if the whole block does not fit, the two bytecode sequences go into a
    # dead factory 1E filler run that a 38 jump skips (F14B)
    sh = [s_ for s_ in secs if s_['va'] > code['va']]
    room = code['rs'] - code['vs']
    hole = None
    if len(build(tail, 0, 0, None)[0]) > room:
        sq = 26                          # 3 + 4 calls + 2 jumps
        for i in range(0x1000, tail - 3):
            if c[i] == 0x38 and c[i + 2] == 0:
                n_ = c[i + 1]
                if n_ >= sq and c[i + 3:i + 3 + n_] == b'\x1e' * n_:
                    hb, SL, SR = seqs(i + 3); hole = (i + 3, SL, SR, hb); break
        assert hole, 'no room'
    L = len(build(tail, 0, 0, hole)[0])
    thunk = S['L']['thunk'] + L          # the import thunks / variables after the signature move by L
    blk, rl, EL, ER = build(tail, thunk - va, sw_va + L - va, hole)
    assert len(blk) == L
    assert not rl
    if hole: c[hole[0]:hole[0] + len(hole[3])] = hole[3]
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, blk))
    for s, e in (('L', EL), ('R', ER)):
        for p in S[s]['pushes']:
            struct.pack_into('<I', out, code['ro'] + p + 1, va + e)
            struct.pack_into('<I', out, code['ro'] + p + 6, thunk)
    _, _, s2 = pe_sections(out)
    cs = next(s for s in s2 if s['name'] == 'CODE')
    assert cs['va'] + cs['vs'] <= min(s['va'] for s in s2 if s['va'] > cs['va'])
    assert len(out) < 65536, len(out)
    return bytes(out), L, hole


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    d = open(src, 'rb').read()
    out, L, hole = make(d, swing_addr(src))
    open(dst, 'wb').write(out); print('wrote', dst, len(out), 'block', L, 'B', 'seqs in hole 0x%x' % hole[0] if hole else '')
