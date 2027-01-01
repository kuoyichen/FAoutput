"""AW-21: far main wheel painter fix. FA has no z-buffer; the main gear calls sit inside the belly subtree, after the
near sponson's faces, so at shallow side views the FAR wheel was painted over the near sponson. Each main wheel is
now drawn early (before the whole model) when the eye is on the other side of the aircraft AND above a plane through
that wheel's centre and the near sponson's lower outer edge; otherwise it is drawn where it always was.
Order nodes cannot skip a branch, so a state byte per wheel decides which of the two calls draws it:
  N_x (plane x=0) writes st=1 (eye on the far side) or 0, by which of its branches runs last;
  P (early call): if st==1 -> st=2, draw;   in-belly call: if st==2 skip, else st=3, draw."""
import struct, copy, os
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
from reasm import VARS
uid = [0x500000]
def nid(): uid[0] += 16; return uid[0]   # step 16: emit maps an else-F0 at+2 too
def op(kind, raw, rels=(), abs_=(), extra=None, at=None):
    return dict(at=at or nid(), kind=kind, raw=bytearray(raw), rels=list(rels), abs=list(abs_), extra=extra)
def node(n, d, a, b):
    return op('node', struct.pack('<BB6h', 6, 0, n[0], d[0], n[1], d[1], n[2], d[2]) + b'\0\0\0\0', rels=[(14, a, 16), (16, b, 18)])
def jmp(t): return op('jmp', b'\x38\0\0', rels=[(1, t, 3)])
def ret(): return op('ret', b'\0\0')
ks = Ks(KS_ARCH_X86, KS_MODE_32)
PH = {'D': 0x11111111, 'R': 0x22222222, 'NEXT': 0x33333333, 'SKIP': 0x44444444}
def x86(src, refs, old_delta):
    """refs: name -> op at (code) ; R = RESUME var"""
    for k, v in PH.items(): src = src.replace(k + '_', hex(v))
    raw = bytearray(b'\xF0\x00' + bytes(ks.asm(src, 0)[0])); ab = []
    for k, v in PH.items():
        i = 0
        while True:
            a = raw.find(struct.pack('<I', v), i)
            if a < 0: break
            if k == 'R': struct.pack_into('<I', raw, a, VARS['RESUME'] + old_delta + 0x1000); ab.append((a, 'var'))
            else: struct.pack_into('<I', raw, a, refs[k] + 0x1000); ab.append((a, 'code'))
            i = a + 4
    return op('f0', raw, abs_=ab)
CONT = 'push NEXT_\npush R_\nret\n'
def set_st(val, data_at, nxt, od): return x86('mov byte ptr [D_], %d\n' % val + CONT, dict(D=data_at, NEXT=nxt), od)
def gate(want, newv, data_at, nxt, skip, od, eq=True):
    j = 'jne' if eq else 'je'
    return x86('cmp byte ptr [D_], %d\n%s skip\nmov byte ptr [D_], %d\n' % (want, j, newv) + CONT +
               'skip:\npush SKIP_\npush R_\nret\n', dict(D=data_at, NEXT=nxt, SKIP=skip), od)

def clone_seq(seq, end_at):
    """copy [cond F0, patch F0, C4, else F0] with fresh ids; the else F0 continues at end_at"""
    cp = [copy.deepcopy(o) for o in seq]
    for o in cp: o['at'] = nid()
    cond, patch, c4, els = cp
    cond['rels'] = [(12, els['at'] + 2, 16, 'r32')]
    def setabs(o, fo, tgt): struct.pack_into('<I', o['raw'], fo, tgt + 0x1000)
    setabs(cond, 17, patch['at']); setabs(patch, [fo for fo, k in patch['abs'] if k == 'code'][0], c4['at'])
    setabs(els, 3, end_at)
    return cp

def apply(ops, old_delta):
    od = old_delta
    i_ret1e = next(i for i, o in enumerate(ops) if o['kind'] == 'ret1e')
    entry = ops[i_ret1e - 2]; assert entry['kind'] == 'jmp'
    root = entry['rels'][0][1]
    idx = {o['at']: i for i, o in enumerate(ops)}
    c4s = [i for i, o in enumerate(ops) if o['kind'] == 'c4' and o['extra'] is None and
           struct.unpack_from('<h', o['raw'], 2)[0] in (16, -16) and ops[i - 2]['kind'] == 'f0']
    assert len(c4s) == 2, c4s
    new_top = []; end = ret(); data = []; pre = []; tail = []
    for ci in sorted(c4s, reverse=True):
        assert not any(r[1] == ops[ci - 2]['at'] for o in ops for r in o['rels'])
        s = 1 if struct.unpack_from('<h', ops[ci]['raw'], 2)[0] > 0 else -1
        i0 = ci - 2; seq = ops[i0:i0 + 4]
        assert [o['kind'] for o in seq] == ['f0', 'f0', 'c4', 'f0'] and seq[3]['extra'] == 'else'
        after = ops[i0 + 4]                                   # what the in-belly sequence continues to
        assert struct.unpack_from('<I', seq[3]['raw'], 3)[0] - 0x1000 == after['at']
        D = op('data', b'\0\0\0\0'); data.append(D)
        # in-belly call: gate before the original sequence
        g = gate(2, 3, D['at'], seq[0]['at'], after['at'], od, eq=False)
        ops.insert(i0, g)
        # early call P
        pr = ret(); cl = clone_seq(seq, pr['at'])
        P = [gate(1, 2, D['at'], cl[0]['at'], pr['at'], od)] + cl + [pr]
        # N_x: st=1 when the eye is on the far side (x*s < 0); last-run branch wins
        r1, r0 = ret(), ret()
        s1 = [set_st(1, D['at'], r1['at'], od), r1]; s0 = [set_st(0, D['at'], r0['at'], od), r0]
        nx = node((32767 * s, 0, 0), (0, 0, 0), s1[0]['at'], s0[0]['at'])      # eye x*s >= 0 -> s1, s0 (s0 last)
        pre.append(nx); tail += s1 + s0 + P
        # eye above the belly plane (up -5, the root node's plane): the belly faces are culled, so drawing the far
        # wheel first is always right; nearer faces (near sponson, fuselage side) then cover it where they should
        n = (0, 32767, 0); d = (0, 5, 0)
        tail.append(('tilt', n, d, P[0]['at']))
        print('main wheel x', 16 * s, 'gate', hex(g['at']))
    # top: N_xR ; N_xL ; N_t1(A=P1, B=N_t2) ; N_t2(A=P2, B=root)
    tilts = [t for t in tail if isinstance(t, tuple)]; tail = [t for t in tail if not isinstance(t, tuple)]
    nt2 = node(tilts[1][1], tilts[1][2], tilts[1][3], root)
    nt1 = node(tilts[0][1], tilts[0][2], tilts[0][3], nt2['at'])
    top = []
    seqn = pre + [nt1]
    E = os.environ.get('EXP')
    if E == '1': seqn = [nt1]
    if E == '2': nt1 = node((0, 32767, 0), (0, 0, 0), root, end['at']); seqn = pre + [nt1]
    for k, nd in enumerate(seqn):
        nxt = seqn[k + 1]['at'] if k + 1 < len(seqn) else end['at']
        top += [nd, jmp(nxt)]
    top += [nt2, jmp(end['at']), end] + data

    if not os.environ.get('NOTOP'): entry['rels'] = [(1, top[0]['at'], 3)]
    out = ops[:i_ret1e + 1] + top + ops[i_ret1e + 1:]
    ph = next(i for i, o in enumerate(out) if o['kind'] == 'parthdr')
    return out[:ph] + tail + out[ph:]
